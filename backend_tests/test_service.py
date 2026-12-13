import asyncio
import secrets
from pathlib import Path

import httpx
import pytest
from conftest import serve
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, RedirectResponse
from playwright.sync_api import expect, sync_playwright
from starlette.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.service import local_service
from pitstop.supervisor import run


def test_pairing_scope_cancel_and_sequence_resume(tmp_path, suite):
    ledger = Ledger(tmp_path)
    token = secrets.token_urlsafe()
    host = "http://127.0.0.1"
    with TestClient(local_service(ledger, suite, token), base_url=host) as client:
        assert client.get("/api/jobs").status_code == 401
        client.headers["authorization"] = "Bearer " + token
        assert (
            client.get(
                "/api/config", headers={"origin": "http://localhost:8001"}
            ).status_code
            == 403
        )
        body = {"authorized": True, "suite": suite.model_dump()}
        assert (
            client.post("/api/jobs", json={**body, "authorized": False}).status_code
            == 422
        )
        other = {**suite.model_dump(), "url": "http://localhost:1234/"}
        assert (
            client.post("/api/jobs", json={**body, "suite": other}).status_code == 403
        )
        created = client.post("/api/jobs", json=body)
        assert created.status_code == 201
        key = created.json()["id"]
        assert client.post("/api/jobs", json=body).status_code == 409
        path = "/api/jobs/" + key
        assert client.post(path + "/cancel").json()["status"] == "cancelled"
        assert client.get(path + "/report").json()["counts"]["untested"] > 0
        events = client.get(path + "/events").json()
        assert events[-1]["type"] == "job.cancelled"
        assert client.get(path + "/evidence/unrecorded.png").status_code == 404
        with client.websocket_connect(
            "ws://127.0.0.1/ws/jobs/" + key, headers={"origin": host}
        ) as stream:
            stream.send_json({"token": token, "after_seq": events[-1]["seq"] - 1})
            assert stream.receive_json() == events[-1]
        with client.websocket_connect(
            "ws://127.0.0.1/ws/jobs/" + key, headers={"origin": host}
        ) as stream:
            stream.send_json({"token": "incorrect"})
            with pytest.raises(WebSocketDisconnect):
                stream.receive_json()


def test_redirect_and_foreign_image_are_blocked(tmp_path, suite):
    foreign_hits = []
    other = FastAPI()

    @other.get("/image")
    def image():
        foreign_hits.append(1)
        return "image"

    with serve(other) as external:
        local = FastAPI()

        @local.get("/page", response_class=HTMLResponse)
        def page():
            return f'<html><title>Scoped</title><img src="{external}/image"></html>'

        @local.get("/redirect")
        def redirect():
            return RedirectResponse(external + "/image")

        with serve(local) as origin:
            for path in ("/page", "/redirect"):
                spec = suite.model_copy(
                    update={"url": origin + path, "journeys": [], "action": None}
                )
                ledger = Ledger(tmp_path)
                key = ledger.create(spec, make_plan(spec))
                asyncio.run(run(ledger, key, spec))
                report = ledger.report(key)
                assert report["counts"]["blocked"] == 4, report
                assert not report["findings"]
                assert report["verdict"] == "Incomplete"
    assert not foreign_hits


def test_garage_uses_private_live_evidence(tmp_path, suite):
    assert Path("dist/index.html").is_file(), (
        "Build the frontend before running the integrated garage test"
    )
    token = secrets.token_urlsafe()
    with (
        serve(local_service(Ledger(tmp_path), suite, token)) as origin,
        sync_playwright() as driver,
    ):
        browser = driver.chromium.launch()
        try:
            page = browser.new_page()
            errors = []
            page.on("pageerror", lambda err: errors.append(str(err)))
            page.goto(origin + "/local")
            page.get_by_label("Runner token").fill(token)
            page.get_by_role("button", name="Connect runner").click()
            page.get_by_label("I authorize").check()
            page.get_by_role("button", name="Start local inspection").click()
            expect(page.get_by_text("Recorded browser events")).to_be_visible()
            page.get_by_role("button", name="View report").wait_for(timeout=65000)
            page.get_by_role("button", name="View report").click()
            report = page.get_by_role("region", name="Service report")
            expect(report).to_contain_text("Needs repair")
            expect(report).to_contain_text("3 failed")
            page.get_by_role("button", name="Back to floor").click()
            page.get_by_role(
                "button", name="Activate Show delivery options", exact=False
            ).click()
            expect(page.get_by_role("dialog")).to_contain_text("Fresh-context replay")
            screenshots = page.get_by_role("dialog").locator(
                'img[alt^="Captured inspection evidence"]'
            )
            expect(screenshots).to_have_count(2)
            assert screenshots.first.evaluate(
                "img => img.complete && img.naturalWidth > 0"
            )
            assert not errors
            headers = {"authorization": "Bearer " + token}
            job = httpx.get(origin + "/api/jobs", headers=headers).json()[0]
            artifact = origin + "/api/jobs/" + job["id"] + "/evidence/action-1.png"
            assert httpx.get(artifact).status_code == 401
            assert httpx.get(artifact, headers=headers).content.startswith(b"\x89PNG")
        finally:
            browser.close()
