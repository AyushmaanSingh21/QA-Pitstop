"""Exercise the optional SDK boundary without sending a hosted request."""

import asyncio
import json
from types import SimpleNamespace

import pytest

from pitstop.foreman import Priority, prioritize
from pitstop.plan import make_plan


def test_hosted_planner_limits_payload_and_preserves_scope(monkeypatch, suite):
    agents = pytest.importorskip("agents")
    plan = make_plan(suite)
    ids = [c.id for c in reversed(plan)]

    async def fake_run(agent, prompt, *, max_turns, run_config):
        data = json.loads(prompt)
        assert data == {
            "discovery_counts": {"links": 2},
            "checks": [c.id for c in plan],
        }
        assert isinstance(agent.model, agents.OpenAIResponsesModel)
        assert max_turns == 1 and agent.model_settings.max_tokens == 512
        assert (
            run_config.tracing_disabled and not run_config.trace_include_sensitive_data
        )
        return SimpleNamespace(
            final_output=Priority(check_ids=ids),
            context_wrapper=SimpleNamespace(
                usage=SimpleNamespace(requests=1, input_tokens=20, output_tokens=10)
            ),
        )

    monkeypatch.setenv("OPENAI_API_KEY", "offline-test-value")
    monkeypatch.setenv("PITSTOP_MODEL", "test-model")
    monkeypatch.setattr(agents.Runner, "run", fake_run)
    ordered, usage = asyncio.run(
        prioritize(plan, {"links": 2, "page_text": "private sample content"})
    )
    assert [c.id for c in ordered] == ids
    assert usage["cost_usd"] is None
