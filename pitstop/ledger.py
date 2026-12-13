"""Single-runner SQLite ledger. Reports are projections of the committed event stream."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path
from uuid import uuid4

from sqlalchemy import (
    JSON,
    Column,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    insert,
    select,
    update,
)
from sqlalchemy.engine import URL

from .contracts import Check, EventKind, Role, Suite
from .issues import issue_history

schema = MetaData()
jobs = Table(
    "jobs",
    schema,
    Column("id", String, primary_key=True),
    Column("suite", JSON, nullable=False),
    Column("plan", JSON, nullable=False),
    Column("started", Float, nullable=False),
    Column("status", String, nullable=False),
    Column("seq", Integer, nullable=False),
)
events = Table(
    "events",
    schema,
    Column("job_id", ForeignKey("jobs.id"), primary_key=True),
    Column("seq", Integer, primary_key=True),
    Column("body", JSON, nullable=False),
)
TERMINALS = {
    "job.completed": "completed",
    "job.failed": "failed",
    "job.cancelled": "cancelled",
}


class Ledger:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.root.mkdir(parents=True, exist_ok=True, mode=0o700)
        self.db = create_engine(
            URL.create("sqlite", database=str(self.root / "jobs.sqlite"))
        )
        schema.create_all(self.db)

    def create(self, suite: Suite, plan: list[Check]) -> str:
        job_id = uuid4().hex
        (self.root / job_id).mkdir(mode=0o700)
        with self.db.begin() as conn:
            conn.execute(
                insert(jobs).values(
                    id=job_id,
                    suite=suite.model_dump(),
                    plan=[c.model_dump() for c in plan],
                    started=datetime.now(UTC).timestamp(),
                    status="running",
                    seq=0,
                )
            )
        return job_id

    def emit(
        self,
        job_id: str,
        kind: EventKind,
        message: str,
        *,
        role: Role | None = None,
        **payload,
    ):
        self._append(job_id, [(kind, message, role, payload)])

    def record_check(self, job_id: str, check: dict):
        role = check["owner"]
        records = [
            (
                "check.completed",
                f"{check['title']}: {check['result']}.",
                role,
                {"passed": check["result"] == "passed", "check": check},
            )
        ]
        if "issue" in check:
            records.append(("finding.created", check["issue"], role, {"check": check}))
        self._append(job_id, records)

    def extend_plan(self, job_id: str, checks: list[Check], suite: dict | None = None):
        """Add engine-validated checks proposed during the run. Report rows follow the plan."""
        with self.db.begin() as conn:
            row = conn.execute(select(jobs).where(jobs.c.id == job_id)).mappings().one()
            if row["status"] != "running":
                return
            values = {"plan": [*row["plan"], *(c.model_dump() for c in checks)]}
            if suite is not None:
                values["suite"] = suite
            conn.execute(update(jobs).where(jobs.c.id == job_id).values(**values))

    def _append(self, job_id: str, records):
        now = datetime.now(UTC)
        with self.db.begin() as conn:
            row = conn.execute(select(jobs).where(jobs.c.id == job_id)).mappings().one()
            if row["status"] != "running":
                return
            seq = row["seq"]
            for kind, message, role, payload in records:
                seq += 1
                event = dict(
                    job_id=job_id,
                    seq=seq,
                    type=kind,
                    agent_id=role or "foreman",
                    timestamp=now.isoformat(),
                    at=max(0, now.timestamp() - row["started"]),
                    message=message,
                    **payload,
                )
                if role:
                    event["role"] = role
                conn.execute(insert(events).values(job_id=job_id, seq=seq, body=event))
            conn.execute(
                update(jobs)
                .where(jobs.c.id == job_id)
                .values(seq=seq, status=TERMINALS.get(kind, "running"))
            )

    def job(self, job_id: str):
        with self.db.connect() as conn:
            row = (
                conn.execute(select(jobs).where(jobs.c.id == job_id)).mappings().first()
            )
            if row is None:
                raise KeyError(job_id)
            return dict(row)

    def history(self):
        with self.db.connect() as conn:
            return [
                dict(r)
                for r in conn.execute(
                    select(jobs).order_by(jobs.c.started.desc())
                ).mappings()
            ]

    def since(self, job_id: str, seq=0):
        with self.db.connect() as conn:
            query = select(events.c.body).where(
                events.c.job_id == job_id, events.c.seq > seq
            )
            return list(conn.scalars(query.order_by(events.c.seq)))

    def recover(self):
        for job in self.history():
            if job["status"] == "running":
                self.emit(job["id"], "job.failed", "Runner stopped before completion.")

    def report(self, job_id: str):
        job = self.job(job_id)
        stream = self.since(job_id)
        results = {
            e["check"]["id"]: e["check"]
            for e in stream
            if e["type"] == "check.completed"
        }
        rows = [
            results.get(
                c["id"],
                {
                    **c,
                    "result": "untested",
                    "actual": "No committed observation.",
                    "attempts": [],
                    "verification": "unverified",
                },
            )
            for c in job["plan"]
        ]
        counts = {
            key: sum(c["result"] == key for c in rows)
            for key in ("passed", "failed", "blocked", "inconclusive", "not_applicable", "untested")
        }
        mandatory = [c["result"] for c in rows if c["mandatory"]]
        # The full catalogue reports undecidable items separately instead of withholding the verdict.
        settled = {"passed", "not_applicable"} | (
            {"inconclusive"} if job["suite"].get("catalogue") == "full" else set())
        verdict = "Roadworthy"
        if job["status"] != "completed":
            verdict = "Incomplete"
        elif "failed" in mandatory:
            verdict = "Needs repair"
        elif any(s not in settled for s in mandatory):
            verdict = "Incomplete"
        report = {
            "job_id": job_id,
            "scope": job["suite"]["url"],
            "goal": job["suite"]["goal"],
            "suite": job["suite"],
            "environment": next(
                (e["environment"] for e in stream if "environment" in e), {}
            ),
            "discovery": next((e["discovery"] for e in stream if "discovery" in e), {}),
            "status": job["status"],
            "verdict": verdict,
            "counts": counts,
            "checks": rows,
            "findings": [e["check"] for e in stream if e["type"] == "finding.created"],
            "duration_seconds": round(stream[-1]["at"], 3) if stream else 0,
            "model_usage": [e["usage"] for e in stream if "usage" in e],
        }
        from .report import enrich
        return enrich(report, stream)

    def issues(self, job_id: str):
        current = self.job(job_id)
        relevant = (job for job in reversed(self.history()) if job["started"] <= current["started"]
                    and job["suite"]["url"] == current["suite"]["url"])
        return issue_history((job, [e["check"] for e in self.since(job["id"]) if e["type"] == "check.completed"])
                             for job in relevant)
