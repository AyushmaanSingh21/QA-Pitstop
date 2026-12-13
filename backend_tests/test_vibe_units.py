"""Fast checks for secret redaction, the static project scan, the fix prompt and the BYOK providers."""
import asyncio
import base64
import json

import pytest
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from conftest import serve
from pitstop.agents.providers import Anthropic, CrewConfig, OpenAICompatible, ProviderError, ToolCall
from pitstop.fixture import FAKE_OPENAI, FAKE_STRIPE, write_vibe_project
from pitstop.projectscan import scan
from pitstop.report import fix_prompt, readiness
from pitstop.secrets import find, redact


def test_secrets_are_found_and_redacted_stably():
    jwt_body = base64.urlsafe_b64encode(json.dumps({"role": "service_role"}).encode()).decode().rstrip("=")
    service = "eyJhbGciOiJIUzI1NiJ9." + jwt_body + ".c2lnbmF0dXJlLXZhbHVl"
    anon = "eyJhbGciOiJIUzI1NiJ9." + base64.urlsafe_b64encode(b'{"role":"anon"}').decode().rstrip("=") + ".c2ln"
    text = f"a={FAKE_OPENAI} b={FAKE_STRIPE} c={service} d={anon}"
    kinds = [s.kind for s in find(text)]
    assert "OpenAI API key" in kinds and "Stripe secret key" in kinds and len(kinds) == 3
    clean = redact(text)
    assert FAKE_OPENAI not in clean and FAKE_STRIPE not in clean and service not in clean and anon in clean
    assert redact(text) == clean  # Same secret, same fingerprint: reports stay comparable across runs.
    assert redact("nothing to see") == "nothing to see"


def test_project_scan_separates_broken_and_corrected(tmp_path):
    broken, _ = scan(write_vibe_project(tmp_path / "broken", broken=True))
    fixed, summary = scan(write_vibe_project(tmp_path / "fixed", broken=False))
    assert {k for k, o in broken.items() if o.status == "failed"} == {
        "code-secrets", "code-env", "code-git-history", "code-public-env", "code-debug", "code-db-rules", "code-sql",
        "code-webhooks", "code-monitoring"}
    assert broken["code-html-sinks"].status == "inconclusive"
    assert {k for k, o in fixed.items() if o.status == "failed"} == set()
    assert "next" in summary["stack"] and "supabase" in summary["stack"]
    history = " ".join(broken["code-git-history"].details)
    assert "scripts/seed.js" in history and FAKE_STRIPE not in history
    assert any("notes" in d for d in broken["code-db-rules"].details)


def test_fix_prompt_orders_by_confidence_and_never_repeats_secrets():
    def check(id, result, severity, confidence, **extra):
        return {"id": id, "title": id.title(), "result": result, "severity": severity, "confidence": confidence,
                "expected": "e", "actual": f"saw {FAKE_OPENAI}", "details": [f"at {FAKE_OPENAI}"],
                "why": "why", "fix": "fix", "path": "/", **extra}
    report = {"suite": {"name": "Shop", "catalogue": "full"}, "scope": "http://127.0.0.1:5173/", "goal": "Sell",
              "status": "completed", "project": {"stack": ["vite"]}, "manual": [{"title": "Backups", "detail": "d"}],
              "checks": [check("low-thing", "failed", "Low", "Confirmed twice"),
                         check("big-thing", "failed", "High", "Confirmed twice"),
                         check("maybe", "inconclusive", "Medium", "Seen once"),
                         check("review", "inconclusive", "Medium", "Needs your review"),
                         check("fine", "passed", "High", "Passed")]}
    prompt = fix_prompt(report)
    assert prompt.index("Big-Thing") < prompt.index("Low-Thing") < prompt.index("Maybe") < prompt.index("Review")
    assert "Fine" not in prompt and FAKE_OPENAI not in prompt and "Backups" in prompt
    assert readiness("completed", report["checks"])["label"] == "Not yet"
    assert readiness("failed", report["checks"][2:])["label"] == "Couldn't tell"
    assert readiness("completed", report["checks"][2:])["label"] == "Ready to ship"


def fake_provider(seen: list):
    app = FastAPI()

    @app.post("/v1/messages")
    async def messages(request: Request):
        seen.append(("anthropic", dict(request.headers), await request.json()))
        return {"content": [{"type": "text", "text": "ok"},
                            {"type": "tool_use", "id": "tu_1", "name": "confirm", "input": {"ok": True}}],
                "usage": {"input_tokens": 12, "output_tokens": 3}}

    @app.post("/v1/chat/completions")
    async def chat(request: Request):
        body = await request.json()
        seen.append(("openai", dict(request.headers), body))
        if body["model"] == "broken":
            return JSONResponse({"error": {"message": "model not found"}}, status_code=404)
        return {"choices": [{"message": {"content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {
            "name": "confirm", "arguments": "{\"ok\": true}"}}]}}], "usage": {"prompt_tokens": 9, "completion_tokens": 2}}

    return app


def test_providers_speak_both_wire_formats():
    seen: list = []
    image = {"type": "image", "media_type": "image/jpeg", "data": "QUJD"}
    history = [{"role": "user", "content": [{"type": "text", "text": "hi"}]},
               {"role": "assistant", "text": "", "tool_calls": [ToolCall("t1", "observe_page", {}),
                                                                ToolCall("t2", "record_note", {"title": "x"})]},
               {"role": "tool", "call_id": "t1", "name": "observe_page", "content": [{"type": "text", "text": "page"},
                                                                                    image]},
               {"role": "tool", "call_id": "t2", "name": "record_note", "content": [{"type": "text", "text": "ok"}]}]
    tool = {"name": "confirm", "description": "d", "parameters": {"type": "object", "properties": {}}}
    with serve(fake_provider(seen)) as origin:
        claude = asyncio.run(Anthropic(origin + "/v1", "ak", "claude-x").complete("sys", history, [tool]))
        gpt = asyncio.run(OpenAICompatible(origin + "/v1", "ok", "gpt-x").complete("sys", history, [tool]))
        with pytest.raises(ProviderError) as failure:
            asyncio.run(OpenAICompatible(origin + "/v1", "secret-value", "broken").complete("sys", history, []))
    assert claude.tool_calls[0].name == gpt.tool_calls[0].name == "confirm"
    assert claude.usage == {"input_tokens": 12, "output_tokens": 3}
    assert "secret-value" not in str(failure.value) and "model not found" in str(failure.value)

    _, headers, body = seen[0]
    assert headers["x-api-key"] == "ak" and headers["anthropic-version"] == "2023-06-01"
    results = body["messages"][2]["content"]
    assert [b["tool_use_id"] for b in results] == ["t1", "t2"]  # Parallel results merge into one user turn.
    assert results[0]["content"][1]["source"]["data"] == "QUJD"

    _, headers, body = seen[1]
    assert headers["authorization"] == "Bearer ok"
    roles = [m["role"] for m in body["messages"]]
    assert roles == ["system", "user", "assistant", "tool", "tool", "user"]  # Images follow the tool turns.
    assert body["messages"][-1]["content"][1]["image_url"]["url"] == "data:image/jpeg;base64,QUJD"


def test_crew_config_from_environment():
    assert CrewConfig.from_env({}) is None
    gemini = CrewConfig.from_env({"PITSTOP_PROVIDER": "gemini", "PITSTOP_MODEL": "gemini-2.5-flash",
                                  "GEMINI_API_KEY": "g-key"})
    assert gemini.base_url.endswith("/v1beta/openai") and gemini.api_key == "g-key"
    assert gemini.chief_model == "gemini-2.5-flash"
    assert "g-key" not in json.dumps(gemini.public())
    with pytest.raises(ValueError):
        CrewConfig.from_env({"PITSTOP_PROVIDER": "openai", "PITSTOP_MODEL": "gpt"})
    local = CrewConfig.from_env({"PITSTOP_PROVIDER": "ollama", "PITSTOP_MODEL": "qwen3"})
    assert local.api_key == "" and local.base_url.startswith("http://127.0.0.1:11434")
