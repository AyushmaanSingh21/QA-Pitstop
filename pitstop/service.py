from __future__ import annotations

import asyncio
import secrets
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal
from uuid import UUID

from fastapi import (
    Depends,
    FastAPI,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from fastapi.responses import FileResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.trustedhost import TrustedHostMiddleware

from .contracts import Contract, Suite, local_origin
from .foreman import prioritize
from .ledger import Ledger
from .plan import make_plan
from .repro import reproduction
from .supervisor import run


class NewJob(Contract):
    suite: Suite
    authorized: Literal[True]


def local_service(ledger: Ledger, template: Suite, token: str, *, hosted_ai=False, crew=None,
                  project: Path | None = None):
    scope = local_origin(template.url)
    tasks: dict[str, asyncio.Task] = {}

    @asynccontextmanager
    async def lifespan(_app):
        ledger.recover()
        yield
        running = list(tasks.values())
        for task in running:
            task.cancel()
        await asyncio.gather(*running, return_exceptions=True)
        ledger.recover()

    app = FastAPI(lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=["127.0.0.1", "localhost"])

    def authenticated(request: Request):
        origin = request.headers.get("origin")
        if origin and origin != "http://" + request.headers.get("host", ""):
            raise HTTPException(403, "Origin mismatch")
        supplied = request.headers.get("authorization", "")
        if not secrets.compare_digest(supplied.encode(), ("Bearer " + token).encode()):
            raise HTTPException(401, "Runner token required")

    private = [Depends(authenticated)]

    def job(key: UUID):
        try:
            return ledger.job(key.hex)
        except KeyError:
            raise HTTPException(404, "Unknown job") from None

    @app.get("/api/config", dependencies=private)
    async def config():
        return {"suite": template.model_dump(), "origin": scope, "hosted_ai": hosted_ai,
                "crew": crew.public() if crew else None, "project": project.name if project else None}

    @app.post("/api/jobs", dependencies=private, status_code=201)
    async def create(body: NewJob):
        if local_origin(body.suite.url) != scope:
            raise HTTPException(403, "Target outside approved origin")
        if body.suite.use_project and project is None:
            raise HTTPException(400, "No project folder was granted when the runner started")
        if body.suite.agents and (crew is None or body.suite.catalogue != "full"):
            raise HTTPException(400, "The AI crew needs a configured model key and the full check-up")
        if any(not task.done() for task in tasks.values()):
            raise HTTPException(409, "The local worker is busy")
        key = ledger.create(body.suite, make_plan(body.suite))
        task = asyncio.create_task(
            run(ledger, key, body.suite, prioritize if hosted_ai else None, crew=crew, project=project)
        )
        tasks[key] = task
        task.add_done_callback(lambda _: tasks.pop(key, None))
        return ledger.job(key)

    @app.get("/api/jobs", dependencies=private)
    async def history():
        return ledger.history()

    @app.get("/api/jobs/{key}", dependencies=private)
    async def snapshot(key: UUID):
        row = job(key)
        return {
            **row,
            "events": ledger.since(key.hex),
            "report": ledger.report(key.hex),
        }

    @app.post("/api/jobs/{key}/cancel", dependencies=private)
    async def cancel(key: UUID):
        job(key)
        task = tasks.get(key.hex)
        if task and not task.done():
            task.cancel()
            await asyncio.gather(task, return_exceptions=True)
            ledger.emit(
                key.hex, "job.cancelled", "Cancelled before starting browser work."
            )
        return job(key)

    @app.get("/api/jobs/{key}/events", dependencies=private)
    async def replay(key: UUID, after_seq: int = Query(0, ge=0)):
        job(key)
        return ledger.since(key.hex, after_seq)

    @app.get("/api/jobs/{key}/report", dependencies=private)
    async def report(key: UUID):
        job(key)
        return ledger.report(key.hex)

    @app.get("/api/jobs/{key}/findings", dependencies=private)
    async def findings(key: UUID):
        job(key)
        return ledger.report(key.hex)["findings"]

    @app.get("/api/jobs/{key}/issues", dependencies=private)
    async def historical_issues(key: UUID):
        job(key)
        return ledger.issues(key.hex)

    @app.get("/api/jobs/{key}/reproductions/{oracle_id}", dependencies=private)
    async def reproduction_script(key: UUID, oracle_id: str):
        suite = Suite.model_validate(job(key)["suite"])
        spec = next((o for o in [*suite.oracles, *suite.proposed] if o.id == oracle_id), None)
        if spec is None:
            raise HTTPException(404, "Unknown oracle")
        return PlainTextResponse(reproduction(suite, spec), media_type="text/x-python", headers={
            "Content-Disposition": f'attachment; filename="reproduce-{spec.id}.py"', "Cache-Control": "no-store"})

    @app.get("/api/jobs/{key}/evidence/{name}", dependencies=private)
    async def evidence(key: UUID, name: str):
        job(key)
        report = ledger.report(key.hex)
        recorded = {
            attempt.get("screenshot")
            for row in report["checks"]
            for attempt in row["attempts"]
        } | {view["screenshot"] for view in report["agent_views"]}
        if name not in recorded or Path(name).name != name:
            raise HTTPException(404, "Unknown artifact")
        path = ledger.root / key.hex / name
        if not path.is_file():
            raise HTTPException(404, "Missing artifact")
        return FileResponse(
            path, media_type="image/jpeg" if name.endswith(".jpg") else "image/png",
            headers={"Cache-Control": "no-store"},
        )

    @app.websocket("/ws/jobs/{key}")
    async def stream(socket: WebSocket, key: UUID):
        if socket.headers.get("origin") != "http://" + socket.headers.get("host", ""):
            await socket.close(code=1008)
            return
        await socket.accept()
        try:
            hello = await asyncio.wait_for(socket.receive_json(), 4)
            if not isinstance(hello, dict) or not secrets.compare_digest(
                str(hello.get("token", "")).encode(), token.encode()
            ):
                await socket.close(code=1008)
                return
            seq = hello.get("after_seq", 0)
            if type(seq) is not int or seq < 0 or seq > ledger.job(key.hex)["seq"]:
                await socket.close(code=1008)
                return
            while True:
                for event in ledger.since(key.hex, seq):
                    await socket.send_json(event)
                    seq = event["seq"]
                latest = ledger.job(key.hex)
                if latest["status"] != "running" and seq == latest["seq"]:
                    await socket.close(code=1000)
                    return
                await asyncio.sleep(0.15)
        except WebSocketDisconnect:
            return
        except (TimeoutError, ValueError, KeyError):
            await socket.close(code=1008)

    dist = Path(__file__).resolve().parents[1] / "dist"
    if (dist / "index.html").is_file():

        @app.get("/local")
        async def garage():
            return FileResponse(dist / "index.html")

        app.mount("/", StaticFiles(directory=dist, html=True))
    return app
