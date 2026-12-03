"""Measure a task board's archived-items flow against its declared UI contract."""

import asyncio

import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from conftest import serve
from pitstop.contracts import Interaction, Suite
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.supervisor import run


@pytest.mark.parametrize(
    "variant,expected",
    [("inactive", "failed"), ("working", "passed"), ("renamed", "blocked")],
)
def test_archived_tasks(tmp_path, variant, expected):
    app = FastAPI()

    @app.get("/", response_class=HTMLResponse)
    def board():
        label = "View history" if variant == "renamed" else "Show archived tasks"
        action = "" if variant == "inactive" else "document.querySelector('#archive').hidden = false"
        return f"""<!doctype html><html lang="en"><title>Task board</title>
        <main><h1>Tasks</h1><p>Prepare release notes</p>
        <button type="button" onclick="{action}">{label}</button>
        <section id="archive" hidden><h2>Archived tasks</h2><p>Send invitations</p></section>
        </main></html>"""

    with serve(app) as origin:
        suite = Suite(
            name="Task board", goal="Inspect archived tasks", url=origin + "/",
            replay_state="stateless_fixture",
            action=Interaction(button="Show archived tasks", heading="Archived tasks"),
        )
        ledger = Ledger(tmp_path)
        key = ledger.create(suite, make_plan(suite))
        asyncio.run(run(ledger, key, suite))
        report = ledger.report(key)
        action = next(check for check in report["checks"] if check["id"] == "action")
        print("task board", variant, report["duration_seconds"], report["counts"])
        assert action["result"] == expected
        assert [item["id"] for item in report["findings"]] == (["action"] if expected == "failed" else [])
        if expected == "failed":
            assert action["verification"] == "confirmed"
            assert len(action["attempts"]) == 2
