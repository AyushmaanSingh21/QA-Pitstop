"""The gated tool loop shared by every crew member, with budgets and a circuit breaker."""
from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, field

from .providers import ProviderError
from .tools import Refused, Toolbox, text

MAX_REPEATS = 2      # a third identical call is refused as a loop
MAX_ERRORS = 5       # consecutive refused or failed calls end the assignment
KEEP_IMAGES = 2      # older screenshots are dropped from the conversation to bound cost


@dataclass
class Budget:
    limit: int
    input_tokens: int = 0
    output_tokens: int = 0
    requests: int = 0
    calls: Counter = field(default_factory=Counter)

    def add(self, usage: dict):
        self.requests += 1
        self.input_tokens += int(usage.get("input_tokens") or 0)
        self.output_tokens += int(usage.get("output_tokens") or 0)

    @property
    def exhausted(self) -> bool:
        return self.input_tokens + self.output_tokens >= self.limit

    def report(self, config) -> dict:
        return {"provider": config.provider, "model": config.model, "chief_model": config.chief_model,
                "requests": self.requests, "input_tokens": self.input_tokens, "output_tokens": self.output_tokens,
                "tool_calls": dict(self.calls), "cost_usd": None}


def prune(messages: list[dict]):
    """Keep only the newest screenshots; replace older ones with a placeholder."""
    seen = 0
    for message in reversed(messages):
        content = message.get("content")
        if not isinstance(content, list):
            continue
        kept = []
        for part in content:
            if part.get("type") == "image":
                seen += 1
                if seen > KEEP_IMAGES:
                    kept.append({"type": "text", "text": "[earlier screenshot omitted]"})
                    continue
            kept.append(part)
        message["content"] = kept


async def run_loop(model, system: str, opening: list[dict], toolbox: Toolbox, max_steps: int,
                   budget: Budget) -> str:
    """Run one assignment. Returns why it ended."""
    messages: list[dict] = [{"role": "user", "content": opening}]
    seen: Counter = Counter()
    errors = 0
    nudged = False
    specs = toolbox.specs()
    for _ in range(max_steps):
        if budget.exhausted:
            return "token budget reached"
        prune(messages)
        try:
            reply = await model.complete(system, messages, specs)
        except ProviderError as error:
            return f"provider error: {error}"
        budget.add(reply.usage)
        messages.append({"role": "assistant", "text": reply.text, "tool_calls": reply.tool_calls})
        if not reply.tool_calls:
            if nudged:
                return "stopped without calling finish"
            nudged = True
            messages.append({"role": "user", "content": text("Continue with a tool call, or call finish if your "
                                                             "contract is complete.")})
            continue
        for call in reply.tool_calls:
            key = call.name + json.dumps(call.arguments, sort_keys=True, default=str)
            seen[key] += 1
            budget.calls[call.name] += 1
            try:
                if seen[key] > MAX_REPEATS:
                    raise Refused("Identical call refused by the loop guard. Try something different or finish.")
                result = await toolbox.call(call.name, call.arguments)
                errors = 0
            except Refused as refusal:
                result, errors = text(f"Refused: {refusal}"), errors + 1
            except Exception as error:  # noqa: BLE001 — a failing tool must not end the inspection
                result, errors = text(f"Tool failed ({type(error).__name__})."), errors + 1
            messages.append({"role": "tool", "call_id": call.id, "name": call.name, "content": result})
        if toolbox.finished is not None:
            return "finished"
        if errors >= MAX_ERRORS:
            return "circuit breaker: repeated errors"
    return "step limit reached"
