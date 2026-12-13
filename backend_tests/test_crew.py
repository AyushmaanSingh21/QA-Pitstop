"""The AI crew end to end against a scripted OpenAI-compatible model: plan, explore, propose, verify, explain."""
import asyncio
import json
import re

from fastapi import FastAPI, Request

from conftest import serve
from pitstop.agents.providers import CrewConfig
from pitstop.contracts import Suite
from pitstop.fixture import FAKE_OPENAI, write_vibe_project
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.supervisor import run

CART_BUTTON = {
    "version": 1, "id": "cart-button", "title": "Cart button has a name",
    "requirement": "Screen reader users can find the cart button by name", "source": "user_goal",
    "severity": "Medium",
    "steps": [{"action": "capture", "target": {"role": "button", "name": "Open cart"}, "save_as": "cart",
               "kind": "presence"}],
    "assertions": [{"operator": "equals", "actual": {"var": "cart"}, "expected": {"value": "visible"}}],
}


def scripted_model(received: list):
    app = FastAPI()

    def reply(*calls, text=None):
        return {"choices": [{"message": {"role": "assistant", "content": text, "tool_calls": [
            {"id": f"call_{i}", "type": "function", "function": {"name": name, "arguments": json.dumps(args)}}
            for i, (name, args) in enumerate(calls)]}}], "usage": {"prompt_tokens": 100, "completion_tokens": 20}}

    @app.post("/v1/chat/completions")
    async def complete(request: Request):
        body = await request.json()
        received.append({"auth": request.headers.get("authorization"), "body": body})
        tools = {t["function"]["name"] for t in body.get("tools", [])}
        if "submit_plan" in tools:
            return reply(("submit_plan", {
                "focus": "Secrets and the cart button",
                "cards": [{"owner": "locksmith", "objective": "Look for exposed keys and an unnamed cart button",
                           "start_path": "/vibe/broken/", "done_when": "One oracle proposed"},
                          {"owner": "hacker", "objective": "x", "start_path": "/", "done_when": "x"},
                          {"owner": "scout", "objective": "Leave the site", "start_path": "//evil.example/",
                           "done_when": "x"}],
                "questions": ["Which pages should only admins see?"]}))
        if "submit_summary" in tools:
            ids = re.findall(r"^- ([a-z0-9-]+):", body["messages"][-1]["content"][0]["text"], re.M)
            return reply(("submit_summary", {"headline": "Fix the exposed key first.", "explanations": [
                {"check_id": ids[0], "explanation": "Plain explanation."},
                {"check_id": "invented-check", "explanation": "Should be dropped."}]}))
        step = sum(1 for m in body["messages"] if m["role"] == "assistant")
        if step == 0:
            return reply(("navigate", {"path": "https://evil.example/steal"}),
                         ("search_code", {"query": "apiKey"}),
                         ("propose_check", {"oracle_json": json.dumps(CART_BUTTON)}),
                         ("propose_check", {"oracle_json": json.dumps({**CART_BUTTON, "id": "rule",
                                                                       "source": "approved_business_rule"})}),
                         ("record_note", {"title": "Icon button", "detail": "The cart icon has no label."}))
        if step == 1:
            return reply(text="I think I am done.")
        return reply(("finish", {"summary": "Proposed one check."}))

    return app


def test_crew_plans_explores_and_engine_verifies(tmp_path, fixture_origin):
    received: list = []
    project = write_vibe_project(tmp_path / "project", broken=True)
    with serve(scripted_model(received)) as model_origin:
        config = CrewConfig("openai_compatible", "scripted", "scripted", "test-key", model_origin + "/v1",
                            vision=True, token_budget=100_000)
        suite = Suite.model_validate({"name": "Vibe crew", "url": f"{fixture_origin}/vibe/broken/",
                                      "goal": "Browse products", "catalogue": "full", "tier": 1,
                                      "agents": True, "use_project": True})
        ledger = Ledger(tmp_path / "runs")
        job = ledger.create(suite, make_plan(suite))
        asyncio.run(run(ledger, job, suite, crew=config, project=project))
    report = ledger.report(job)
    events = ledger.since(job)
    assert report["status"] == "completed", events[-1]

    # The plan kept only the valid card, and the owner question surfaced.
    plan = next(e for e in events if e["type"] == "plan.created" and e.get("cards") is not None)
    assert [c["owner"] for c in plan["cards"]] == ["locksmith"]
    assert plan["prompt"].startswith("crew_chief@")
    assert report["questions"] and "admins" in report["questions"][0]["question"]

    # The proposed oracle became a check that the engine ran twice in fresh contexts.
    check = next(c for c in report["checks"] if c["id"] == "oracle-locksmith-cart-button")
    assert check["proposed_by"] == "locksmith"
    assert (check["result"], check["verification"]) == ("failed", "confirmed")
    assert len(check["attempts"]) == 2
    assert "oracle-locksmith-rule" not in {c["id"] for c in report["checks"]}
    assert report["suite"]["proposed"][0]["id"] == "locksmith-cart-button"

    # Guard rails answered the model instead of acting.
    tool_results = [m["content"] for r in received for m in r["body"]["messages"] if m["role"] == "tool"]
    assert any(t.startswith("Refused: Use a local path") for t in tool_results)
    assert any("only the owner can approve" in t for t in tool_results)
    assert any("Continue with a tool call" in json.dumps(r["body"]["messages"][-1]) for r in received)

    # The key reached only the configured endpoint, and secrets never reached the model.
    assert {r["auth"] for r in received} == {"Bearer test-key"}
    everything = json.dumps([r["body"] for r in received])
    assert FAKE_OPENAI not in everything
    assert "[REDACTED OpenAI API key" in everything
    assert "data:image/jpeg;base64," in everything

    # Screenshots, notes, summary and usage reach the report.
    assert report["agent_views"] and all((tmp_path / "runs" / job / v["screenshot"]).is_file()
                                         for v in report["agent_views"])
    assert report["notes"][0]["role"] == "locksmith"
    summary = report["summary"]
    assert summary["headline"] == "Fix the exposed key first."
    assert [e["check_id"] for e in summary["explanations"]] != ["invented-check"]
    assert all(e["check_id"] != "invented-check" for e in summary["explanations"])
    assert report["model_usage"][-1]["requests"] == len(received)
    assert FAKE_OPENAI not in json.dumps(report)
