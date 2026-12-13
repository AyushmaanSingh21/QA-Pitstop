import ast
import secrets
import subprocess
import sys

from starlette.testclient import TestClient

from conftest import serve
from test_dsl import CART_RULE, cart_app, spec
from pitstop.contracts import Suite
from pitstop.dsl import OracleSpec
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.repro import reproduction
from pitstop.service import local_service


def test_hostile_text_stays_inert_in_generated_scripts():
    hostile = '""" + __import__("os").system("x") + """\nimport os'
    oracle = OracleSpec.model_validate(spec(requirement=hostile[:160], steps=[
        *CART_RULE["steps"], {"action": "fill", "target": "note", "value": "'); import os; ('"}]))
    script = reproduction(Suite(name="Cart", url="http://127.0.0.1:9/", goal="Cart"), oracle)
    tree = ast.parse(script)
    imported = {alias.name for node in ast.walk(tree) if isinstance(node, (ast.Import, ast.ImportFrom))
                for alias in node.names}
    assert imported == {"re", "sys", "Decimal", "localcontext", "expect", "sync_playwright"}
    assert not any(isinstance(n, ast.Call) and getattr(n.func, "id", "") == "__import__" for n in ast.walk(tree))


def test_exported_script_reproduces_outside_the_garage(tmp_path):
    suite = Suite(name="Cart", url="http://127.0.0.1:9/", goal="Cart", oracles=[CART_RULE])
    ledger = Ledger(tmp_path)
    key = ledger.create(suite, make_plan(suite))
    token = secrets.token_urlsafe()
    with TestClient(local_service(ledger, suite, token), base_url="http://127.0.0.1") as client:
        assert client.get(f"/api/jobs/{key}/reproductions/cart-quantity").status_code == 401
        client.headers["authorization"] = "Bearer " + token
        assert client.get(f"/api/jobs/{key}/reproductions/other").status_code == 404
        response = client.get(f"/api/jobs/{key}/reproductions/cart-quantity")
    assert response.status_code == 200 and "reproduce-cart-quantity.py" in response.headers["content-disposition"]
    script = tmp_path / "reproduce.py"
    script.write_text(response.text, encoding="utf8")
    outcomes = {}
    for variant in ("broken", "correct", "renamed"):
        with serve(cart_app(variant)) as origin:
            done = subprocess.run([sys.executable, str(script), origin], capture_output=True, text=True,
                                  errors="replace", timeout=60)
        outcomes[variant] = done.returncode
        print("repro", variant, done.returncode, done.stdout.strip().replace("\n", " | "))
    assert outcomes == {"broken": 1, "correct": 0, "renamed": 2}


def test_garage_reviews_oracle_and_downloads_its_reproduction(tmp_path):
    from playwright.sync_api import expect, sync_playwright
    token = secrets.token_urlsafe()
    with serve(cart_app("broken")) as target:
        suite = Suite(name="Cart", url=target + "/", goal="Cart totals", replay_state="stateless_fixture",
                      oracles=[CART_RULE])
        with serve(local_service(Ledger(tmp_path), suite, token)) as origin, sync_playwright() as driver:
            browser = driver.chromium.launch()
            try:
                page = browser.new_page(accept_downloads=True)
                page.goto(origin + "/local")
                page.get_by_label("Runner token").fill(token)
                page.get_by_role("button", name="Connect runner").click()
                page.get_by_text("Review planned checks").click()
                expect(page.get_by_text("Cart quantity consistency (approved business rule, v1)")).to_be_visible()
                page.get_by_label("I authorize").check()
                page.get_by_role("button", name="Start local inspection").click()
                page.get_by_role("button", name="View report").wait_for(timeout=65000)
                page.get_by_role("button", name="View report").click()
                expect(page.get_by_role("region", name="Service report")).to_contain_text("Needs repair")
                with page.expect_download() as info:
                    page.get_by_role("button", name="Export reproduction: Cart quantity consistency").click()
                download = info.value
                assert download.suggested_filename == "reproduce-cart-quantity.py"
                script = download.path().read_text(encoding="utf8")
                assert "def main():" in script and repr(target) in script
            finally:
                browser.close()
