"""Declared signed-out navigation and subscription dashboard contracts."""
import asyncio

import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

from conftest import serve
from pitstop.contracts import Journey, ProductOracle, Suite
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.supervisor import run


@pytest.mark.parametrize("application", ["account", "dashboard", "chat"])
@pytest.mark.parametrize("broken", [True, False])
def test_declared_workflows(tmp_path, application, broken):
    app = FastAPI()
    goals = {
        "account": "Signed-out account navigation presents the sign-in screen",
        "dashboard": "The displayed monthly charge equals active seats times seat price",
        "chat": "The chat help link opens the conversation guide",
    }
    label, path, heading = (
        ("My account", "/account", "Sign in")
        if application == "account" else ("Chat help", "/guide", "Conversation guide")
    )

    @app.get("/", response_class=HTMLResponse)
    def entry():
        amount = "84.00" if broken else "96.00"
        content = (
            f'<p>Seat price <span data-testid="price">12.00</span></p>'
            f'<p>Active seats <span data-testid="seats">8</span></p>'
            f'<p>Monthly charge <span data-testid="charge">{amount}</span></p>'
            if application == "dashboard" else f'<a href="{path}">{label}</a>'
        )
        return f'<html lang="en"><title>Workspace</title><main><h1>Workspace</h1>{content}</main></html>'

    @app.get(path, response_class=HTMLResponse)
    def destination():
        title = "Page unavailable" if broken else heading
        return f'<html lang="en"><title>Workspace</title><main><h1>{title}</h1></main></html>'

    with serve(app) as origin:
        suite = Suite(name=application, goal=goals[application], url=origin + "/")
        if application == "dashboard":
            suite.product_oracle = ProductOracle(
                version=1, requirement=suite.goal, unit_price="price", quantity="seats", subtotal="charge",
            )
            check_id = "subtotal-v1"
        else:
            suite.journeys = [Journey(persona="Visitor", link=label, path=path, heading=heading)]
            check_id = "journey-0"
        ledger = Ledger(tmp_path)
        key = ledger.create(suite, make_plan(suite))
        asyncio.run(run(ledger, key, suite))
        report = ledger.report(key)
        print(application, "broken" if broken else "corrected", report["duration_seconds"], report["counts"])
        check = next(row for row in report["checks"] if row["id"] == check_id)
        assert check["result"] == ("failed" if broken else "passed")
        assert [row["id"] for row in report["findings"]] == ([check_id] if broken else [])
        if broken:
            assert len(check["attempts"]) == 2 and check["verification"] == "confirmed"
