from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from importlib.metadata import version
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import Browser, Error, async_playwright

from .browser import Unavailable, discovery, observe
from .contracts import Check, Observation, Suite
from .ledger import Ledger


@asynccontextmanager
async def driver_session():
    # Cancellation during driver startup can leave an unowned subprocess.
    # Finish acquiring it before propagating cancellation, then always stop it.
    startup = asyncio.create_task(async_playwright().start())
    try:
        driver = await asyncio.shield(startup)
    except asyncio.CancelledError:
        driver = await startup
        await driver.stop()
        raise
    try:
        yield driver
    finally:
        await driver.stop()


def reconcile(check: Check, first: Observation, replay: Observation | None) -> dict:
    attempts = [first] + ([replay] if replay else [])
    status = first.status
    verification = "observed"
    actual = first.actual
    if check.surface == "project":
        # Static findings come from reading files; re-reading them cannot add independent evidence.
        verification = "static" if first.status == "failed" else "observed"
    elif first.status == "failed":
        confirmed = (
            replay and replay.status == "failed" and replay.signature == first.signature
        )
        status = "failed" if confirmed else "inconclusive"
        verification = "confirmed" if confirmed else "unverified"
        if not confirmed:
            actual += " Independent replay did not reproduce the same mismatch."
    result = dict(
        **check.model_dump(),
        result=status,
        actual=actual,
        verification=verification,
        details=first.details,
        attempts=[o.model_dump(exclude_none=True) for o in attempts],
    )
    if first.severity:
        result["severity"] = first.severity
    if first.status == "failed":
        result["issue"] = check.title + " — " + first.actual
    return result


async def execute(
    ledger: Ledger,
    job_id: str,
    suite: Suite,
    browser: Browser,
    planner: Callable[..., Awaitable] | None = None,
    crew_config=None,
    project_root: Path | None = None,
):
    def emit(kind, msg, role=None, **fields):
        ledger.emit(job_id, kind, msg, role=role, **fields)

    plan = [Check.model_validate(c) for c in ledger.job(job_id)["plan"]]
    emit(
        "browser.action",
        "Recorded browser environment.",
        environment={
            "browser": "chromium",
            "browser_version": browser.version,
            "playwright": version("playwright"),
            "locale": "en-US",
            "timezone": "UTC",
            "height": 812,
            "widths": [1440, 768, 375] if suite.catalogue == "full" else [1440, 375],
        },
    )
    try:
        info = await discovery(browser, suite)
        emit(
            "browser.action",
            f"Observed {len(info.get('pages') or {}) or 1} page(s) and their controls.",
            discovery=info,
        )
    except (Error, Unavailable, ValueError):
        info = {}
        emit(
            "browser.action",
            "Discovery unavailable; each planned check will verify its prerequisites.",
        )
    scan: dict[str, Observation] = {}
    project = None
    if suite.use_project and project_root:
        from .projectscan import Project, scan as scan_project
        scan, summary = await asyncio.to_thread(scan_project, project_root)
        project = await asyncio.to_thread(Project, project_root)
        emit("browser.action", f"Read {summary['files']} project file(s) without changing them.", "locksmith",
             project=summary)
    if planner:
        try:
            async with asyncio.timeout(25):
                plan, usage = await planner(plan, info)
            emit(
                "plan.created",
                "Foreman prioritized the declared inspection plan.",
                usage=usage,
            )
        except Exception as error:  # noqa: BLE001 — optional provider failures preserve the declared plan
            emit(
                "plan.created",
                f"Hosted prioritization unavailable ({type(error).__name__}); using the declared plan.",
                usage={"requests": None, "cost_usd": None},
            )
    else:
        emit(
            "plan.created",
            "Foreman selected the declared deterministic plan.",
            usage={"requests": 0, "cost_usd": 0},
        )
    crew, cards = None, []
    if crew_config is not None and suite.agents:
        from .agents.crew import Crew
        crew = Crew(crew_config, emit, suite, browser, ledger.root / job_id, project)
        try:
            cards = await crew.plan(info, plan)
        except Exception as error:  # noqa: BLE001 — the deterministic plan still runs
            emit("plan.created", f"Crew Chief planning failed ({type(error).__name__}); continuing.")
    entry = urlsplit(suite.url).path or "/"
    ctx = {"discovery": info}
    for role in dict.fromkeys([*(c.owner for c in plan), *(card.owner for card in cards)]):
        emit("agent.assigned", f"Assigned {role} inspection.", role=role)
        for card in (c for c in cards if c.owner == role):
            try:
                proposals, _ = await crew.explore(card, info, plan)
            except Exception as error:  # noqa: BLE001 — one failed exploration must not stop the job
                emit("browser.action", f"{role.capitalize()} exploration stopped ({type(error).__name__}).", role)
                continue
            if proposals:
                from .agents.crew import oracle_check
                suite = suite.model_copy(update={"proposed": [*suite.proposed, *proposals]})
                added = [oracle_check(spec, entry, role) for spec in proposals]
                ledger.extend_plan(job_id, added, suite.model_dump())
                plan += added
        for check in (c for c in plan if c.owner == role):
            emit("agent.working", check.title, role=role)
            replay = None
            if check.surface == "project":
                first = scan.get(check.id) or Observation(
                    status="blocked", actual="The project folder was not granted to this runner.")
                repeatable = False
            else:
                first = await observe(browser, suite, check, ledger.root / job_id, 1, ctx)
                repeatable = (check.id != "action" and not check.stateful) or suite.replay_state == "stateless_fixture"
                if first.status == "failed" and repeatable:
                    emit(
                        "browser.action",
                        "Repeating the assertion in a fresh context.",
                        role=role,
                    )
                    replay = await observe(browser, suite, check, ledger.root / job_id, 2, ctx)
            result = reconcile(check, first, replay)
            if first.status == "failed" and not repeatable and check.surface != "project":
                result["actual"] = first.actual + " Equivalent initial application state was not declared; confirmation withheld."
            ledger.record_check(job_id, result)
        emit(
            "agent.completed",
            f"{role.capitalize()} finished the assigned checks.",
            role=role,
        )
    if crew is not None:
        summary = None
        try:
            summary = await crew.summarize(ledger.report(job_id))
        except Exception:  # noqa: BLE001 — the report stands without the narrative
            pass
        emit("report.summary", "Crew Chief filed the summary." if summary else "Crew Chief recorded usage.",
             summary=summary, usage=crew.budget.report(crew_config))


async def run(ledger: Ledger, job_id: str, suite: Suite, planner=None, timeout=None, *, crew=None,
              project: Path | None = None):
    ledger.emit(job_id, "job.started", "Local browser inspection started.")
    if timeout is None:
        timeout = 1500 if (suite.agents and crew) else 600 if suite.catalogue == "full" else 120
    try:
        async with asyncio.timeout(timeout):
            async with driver_session() as driver:
                browser = await driver.chromium.launch(
                    args=[
                        "--disable-background-networking",
                        "--force-webrtc-ip-handling-policy=disable_non_proxied_udp",
                        "--proxy-server=http://127.0.0.1:9",
                        "--proxy-bypass-list=<-loopback>",
                    ]
                )
                try:
                    await execute(ledger, job_id, suite, browser, planner, crew, project)
                finally:
                    await browser.close()
        ledger.emit(job_id, "job.completed", "Inspection report ready.")
    except asyncio.CancelledError:
        ledger.emit(
            job_id,
            "job.cancelled",
            "Inspection cancelled; remaining checks are untested.",
        )
        raise
    except TimeoutError:
        ledger.emit(job_id, "job.failed", "Inspection exceeded its time budget.")
    except Exception as error:  # noqa: BLE001 — supervisor boundary persists a sanitized terminal event
        # Exceptions from a page or model provider can contain private inputs.
        ledger.emit(
            job_id, "job.failed", f"Inspection interrupted ({type(error).__name__})."
        )
