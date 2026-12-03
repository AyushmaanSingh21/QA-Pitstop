from __future__ import annotations

import asyncio
from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
from importlib.metadata import version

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
    if first.status == "failed":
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
        attempts=[o.model_dump(exclude_none=True) for o in attempts],
    )
    if first.status == "failed":
        result["issue"] = check.title + " — " + first.actual
    return result


async def execute(
    ledger: Ledger,
    job_id: str,
    suite: Suite,
    browser: Browser,
    planner: Callable[..., Awaitable] | None = None,
):
    def emit(kind, msg, **fields):
        ledger.emit(job_id, kind, msg, **fields)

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
            "widths": [1440, 375],
        },
    )
    try:
        info = await discovery(browser, suite)
        emit(
            "browser.action",
            "Observed entry document and available controls.",
            discovery=info,
        )
    except (Error, Unavailable, ValueError):
        info = {}
        emit(
            "browser.action",
            "Discovery unavailable; each planned check will verify its prerequisites.",
        )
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
    for role in dict.fromkeys(c.owner for c in plan):
        emit("agent.assigned", f"Assigned {role} inspection.", role=role)
        for check in (c for c in plan if c.owner == role):
            emit("agent.working", check.title, role=role)
            first = await observe(browser, suite, check, ledger.root / job_id, 1)
            replay = None
            repeatable = (check.id != "action" and not check.stateful) or suite.replay_state == "stateless_fixture"
            if first.status == "failed" and repeatable:
                emit(
                    "browser.action",
                    "Repeating the assertion in a fresh context.",
                    role=role,
                )
                replay = await observe(browser, suite, check, ledger.root / job_id, 2)
            result = reconcile(check, first, replay)
            if first.status == "failed" and not repeatable:
                result["actual"] = first.actual + " Equivalent initial application state was not declared; confirmation withheld."
            ledger.record_check(job_id, result)
        emit(
            "agent.completed",
            f"{role.capitalize()} finished the assigned checks.",
            role=role,
        )


async def run(ledger: Ledger, job_id: str, suite: Suite, planner=None, timeout=120):
    ledger.emit(job_id, "job.started", "Local browser inspection started.")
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
                    await execute(ledger, job_id, suite, browser, planner)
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
