import asyncio

from fastapi import FastAPI
from fastapi.responses import HTMLResponse
import pytest

from conftest import serve
from pitstop.contracts import ProductOracle, Suite
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.supervisor import run


@pytest.mark.parametrize("displayed,expected", [("119.00", "failed"), ("120.00", "passed"), ("pending", "blocked")])
def test_room_quote(tmp_path, displayed, expected):
    app = FastAPI()

    @app.get("/", response_class=HTMLResponse)
    def quote():
        return f"""<html lang="en"><title>Room quote</title><main><h1>Stay estimate</h1>
        <p>Nightly rate <span data-testid="rate">40.00</span></p>
        <p>Nights <span data-testid="nights">3</span></p>
        <p>Pre-tax quote <span data-testid="quote">{displayed}</span></p></main></html>"""

    with serve(app) as origin:
        suite = Suite(name="Room quote", url=origin + "/", goal="Check quoted accommodation price",
                      product_oracle=ProductOracle(version=1, requirement="Room charge before taxes equals nightly rate times nights",
                                                   unit_price="rate", quantity="nights", subtotal="quote"))
        ledger = Ledger(tmp_path)
        key = ledger.create(suite, make_plan(suite))
        asyncio.run(run(ledger, key, suite))
        report = ledger.report(key)
        check = next(c for c in report["checks"] if c["id"] == "subtotal-v1")
        print("booking", expected, report["duration_seconds"], report["counts"])
        assert check["result"] == expected
        assert len(report["findings"]) == int(expected == "failed")
        if expected == "failed":
            assert check["verification"] == "confirmed" and len(check["attempts"]) == 2
