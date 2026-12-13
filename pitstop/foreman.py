"""Optional hosted prioritization. Only aggregate counts and fixed check IDs leave the runner."""

import json
import os

from pydantic import BaseModel

from .contracts import Check


class Priority(BaseModel):
    check_ids: list[str]


def order_checks(plan: list[Check], ids: list[str]) -> list[Check]:
    by_id = {c.id: c for c in plan}
    if sorted(ids) != sorted(by_id):
        raise ValueError("Foreman returned an incomplete or out-of-scope plan")
    return [by_id[key] for key in ids]


async def prioritize(plan: list[Check], discovery: dict):
    from agents import Agent, ModelSettings, OpenAIResponsesModel, RunConfig, Runner
    from openai import AsyncOpenAI

    model_name = os.environ["PITSTOP_MODEL"]
    async with AsyncOpenAI(timeout=20, max_retries=0) as client:
        agent = Agent(
            name="Foreman",
            model=OpenAIResponsesModel(model_name, client),
            instructions="Order every supplied check ID exactly once. Prioritize functional and then visual regressions based on the discovery counts. You cannot change scope or outcomes.",
            output_type=Priority,
            model_settings=ModelSettings(max_tokens=max(64, min(512, int(os.getenv("PITSTOP_OUTPUT_LIMIT", "512")))), store=False),
        )
        safe_counts = {
            k: int(discovery[k])
            for k in ("buttons", "links", "forms")
            if k in discovery
        }
        prompt = json.dumps(
            {"discovery_counts": safe_counts, "checks": [c.id for c in plan]}
        )
        result = await Runner.run(
            agent,
            prompt,
            max_turns=1,
            run_config=RunConfig(
                tracing_disabled=True, trace_include_sensitive_data=False
            ),
        )
        usage = result.context_wrapper.usage
        return order_checks(plan, result.final_output.check_ids), {
            "model": model_name,
            "requests": usage.requests,
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "cost_usd": None,
        }
