import asyncio

import pytest
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from pydantic import ValidationError

from conftest import serve
from pitstop.contracts import Suite
from pitstop.dsl import OracleSpec
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.supervisor import run

CART_RULE = {
    "version": 1, "id": "cart-quantity", "title": "Cart quantity consistency",
    "requirement": "Checkout 3.2: line subtotal equals unit price times quantity before discounts",
    "source": "approved_business_rule", "severity": "High",
    "steps": [
        {"action": "capture", "target": "price", "save_as": "unit_price"},
        {"action": "capture", "target": "qty", "save_as": "before"},
        {"action": "click", "target": "increase"},
        {"action": "capture", "target": "qty", "save_as": "after"},
        {"action": "capture", "target": "subtotal", "save_as": "subtotal"},
    ],
    "assertions": [
        {"operator": "equals", "actual": {"var": "after"},
         "expected": {"add": [{"var": "before"}, {"value": "1"}]}},
        {"operator": "equals", "actual": {"var": "subtotal"},
         "expected": {"multiply": [{"var": "unit_price"}, {"var": "after"}]}},
    ],
}


def spec(**changes):
    return {**CART_RULE, **changes}


@pytest.mark.parametrize("change,message", [
    ({"assertions": [{"operator": "equals", "actual": {"var": "missing"}, "expected": {"value": "1"}}]}, "before it is captured"),
    ({"steps": [*CART_RULE["steps"], {"action": "capture", "target": "qty", "save_as": "after"}]}, "captured twice"),
    ({"steps": [{"action": "capture", "target": "name", "save_as": "name", "kind": "text"}],
      "assertions": [{"operator": "equals", "actual": {"multiply": [{"var": "name"}, {"value": "2"}]}, "expected": {"value": "1"}}]},
     "numeric operands"),
    ({"steps": [{"action": "evaluate", "script": "alert(1)"}]}, "action"),
    ({"steps": [{"action": "navigate", "path": "//evil.test/"}]}, "path"),
    ({"source": "ai_guess"}, "source"),
])
def test_invalid_oracles_are_rejected_before_execution(change, message):
    with pytest.raises(ValidationError, match=message):
        OracleSpec.model_validate(spec(**change))


def test_suite_rejects_duplicate_oracle_ids_and_plans_stateful_checks():
    with pytest.raises(ValidationError, match="unique"):
        Suite(name="Cart", url="http://127.0.0.1:9/", goal="Cart", oracles=[CART_RULE, CART_RULE])
    suite = Suite(name="Cart", url="http://127.0.0.1:9/", goal="Cart",
                  oracles=[CART_RULE, spec(id="read-only", steps=CART_RULE["steps"][:2],
                                           assertions=[{"operator": "greater_than", "actual": {"var": "unit_price"},
                                                        "expected": {"value": "0"}}])])
    checks = {c.id: c for c in make_plan(suite)}
    assert checks["oracle-cart-quantity"].stateful and checks["oracle-cart-quantity"].severity == "High"
    assert not checks["oracle-read-only"].stateful
    assert "Assert subtotal equals (unit_price × after)." in checks["oracle-cart-quantity"].steps


def cart_app(variant: str) -> FastAPI:
    app = FastAPI()
    total = "price * qty" if variant != "broken" else "price * (qty === 1 ? 1 : qty - 1)"
    button = '<button type="button" data-testid="increase">Add one</button>' if variant != "renamed" else \
        '<button type="button" data-testid="plus">Add one</button>'

    @app.get("/", response_class=HTMLResponse)
    def cart():
        return f"""<html lang="en"><title>Cart</title><main><h1>Cart</h1>
        <p>Price <span data-testid="price">$1,250.50</span></p>
        <p>Quantity <span data-testid="qty">1</span> {button}</p>
        <p>Subtotal <span data-testid="subtotal">$1,250.50</span></p></main>
        <script>
          let qty = 1; const price = 1250.50;
          document.querySelector('button').addEventListener('click', () => {{
            qty += 1;
            document.querySelector('[data-testid=qty]').textContent = qty;
            document.querySelector('[data-testid=subtotal]').textContent =
              '$' + ({total}).toLocaleString('en-US', {{minimumFractionDigits: 2}});
          }});
        </script></html>"""

    return app


@pytest.mark.parametrize("variant,replay,expected,verification", [
    ("correct", "stateless_fixture", "passed", "observed"),
    ("broken", "stateless_fixture", "failed", "confirmed"),
    ("broken", "unknown", "inconclusive", "unverified"),
    ("renamed", "stateless_fixture", "blocked", "observed"),
])
def test_cart_oracle_end_to_end(tmp_path, variant, replay, expected, verification):
    with serve(cart_app(variant)) as origin:
        suite = Suite(name="Cart", url=origin + "/", goal="Cart totals", replay_state=replay, oracles=[CART_RULE])
        ledger = Ledger(tmp_path)
        key = ledger.create(suite, make_plan(suite))
        asyncio.run(run(ledger, key, suite))
        report = ledger.report(key)
    check = next(c for c in report["checks"] if c["id"] == "oracle-cart-quantity")
    print("dsl", variant, replay, report["duration_seconds"], check["result"], check["actual"])
    assert check["result"] == expected and check["verification"] == verification
    if variant == "broken":
        assert "subtotal = 1250.50" in check["actual"] and "2501.00" in check["actual"]
        assert len(check["attempts"]) == (2 if replay == "stateless_fixture" else 1)
    if replay == "unknown":
        assert "confirmation withheld" in check["actual"]
    if variant == "renamed":
        assert "increase was missing" in check["actual"]
