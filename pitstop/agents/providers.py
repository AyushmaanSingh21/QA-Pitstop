"""Bring-your-own-key model providers behind one small interface.

Messages use a neutral shape:
  {"role": "user", "content": [parts]}
  {"role": "assistant", "text": str, "tool_calls": [ToolCall]}
  {"role": "tool", "call_id": str, "name": str, "content": [parts]}
where a part is {"type": "text", "text": ...} or {"type": "image", "media_type": ..., "data": base64}.

Only the Python standard library is used, so the frozen desktop runtime stays small.
The API key is sent only to the configured endpoint and never appears in errors.
"""
from __future__ import annotations

import asyncio
import json
import os
import time
import urllib.error
import urllib.request
from dataclasses import dataclass, field

PRESETS = {
    "gemini": "https://generativelanguage.googleapis.com/v1beta/openai",
    "openai": "https://api.openai.com/v1",
    "openrouter": "https://openrouter.ai/api/v1",
    "ollama": "http://127.0.0.1:11434/v1",
    "anthropic": "https://api.anthropic.com/v1",
}
KEY_VARIABLES = {"gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"), "openai": ("OPENAI_API_KEY",),
                 "anthropic": ("ANTHROPIC_API_KEY",), "openrouter": ("OPENROUTER_API_KEY",)}


class ProviderError(Exception):
    """A sanitized provider failure that is safe to log and show."""


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: dict


@dataclass
class Reply:
    text: str
    tool_calls: list[ToolCall]
    usage: dict = field(default_factory=dict)


@dataclass
class CrewConfig:
    provider: str
    model: str
    chief_model: str
    api_key: str
    base_url: str
    vision: bool = True
    token_budget: int = 600_000

    @classmethod
    def from_env(cls, env=os.environ) -> "CrewConfig | None":
        provider = (env.get("PITSTOP_PROVIDER") or "").strip().lower()
        model = (env.get("PITSTOP_MODEL") or "").strip()
        if not provider or not model:
            return None
        if provider not in PRESETS and provider != "openai_compatible":
            raise ValueError(f"Unknown provider {provider}")
        key = env.get("PITSTOP_API_KEY") or next(
            (env[v] for v in KEY_VARIABLES.get(provider, ()) if env.get(v)), "")
        base = (env.get("PITSTOP_BASE_URL") or PRESETS.get(provider, "")).rstrip("/")
        if not base:
            raise ValueError("openai_compatible needs PITSTOP_BASE_URL")
        if not key and provider not in ("ollama", "openai_compatible"):
            raise ValueError(f"No API key configured for {provider}")
        return cls(provider, model, (env.get("PITSTOP_CHIEF_MODEL") or model).strip(), key, base,
                   env.get("PITSTOP_VISION", "1") != "0", int(env.get("PITSTOP_TOKEN_BUDGET") or 600_000))

    def public(self) -> dict:
        return {"provider": self.provider, "model": self.model, "chief_model": self.chief_model,
                "vision": self.vision, "token_budget": self.token_budget}


def _post(url: str, headers: dict, body: dict, timeout: float) -> dict:
    data = json.dumps(body).encode()
    for attempt in range(3):
        request = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers},
                                         method="POST")
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return json.loads(response.read())
        except urllib.error.HTTPError as error:
            detail = ""
            try:
                payload = json.loads(error.read() or b"{}")
                if isinstance(payload, list) and payload:
                    payload = payload[0]
                message = payload.get("error", payload) if isinstance(payload, dict) else payload
                detail = message.get("message", "") if isinstance(message, dict) else str(message)
            except (ValueError, AttributeError):
                pass
            if error.code in (429, 500, 502, 503, 529) and attempt < 2:
                wait = min(float(error.headers.get("retry-after") or 2 ** (attempt + 1)), 20)
                time.sleep(wait)
                continue
            raise ProviderError(f"Provider returned HTTP {error.code}{': ' + detail[:300] if detail else ''}") from None
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            if attempt < 2:
                time.sleep(2)
                continue
            raise ProviderError(f"Could not reach the provider ({type(error).__name__})") from None
        except ValueError:
            raise ProviderError("The provider returned an unreadable response") from None
    raise ProviderError("The provider kept failing")


class OpenAICompatible:
    """Chat Completions with function calling: OpenAI, Gemini, OpenRouter, Ollama, LM Studio."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 90):
        self.base_url, self.api_key, self.model, self.timeout = base_url, api_key, model, timeout

    @staticmethod
    def _parts(parts: list[dict]) -> list[dict]:
        out = []
        for part in parts:
            if part["type"] == "text":
                out.append({"type": "text", "text": part["text"]})
            else:
                out.append({"type": "image_url",
                            "image_url": {"url": f"data:{part['media_type']};base64,{part['data']}"}})
        return out

    def _messages(self, system: str, messages: list[dict]) -> list[dict]:
        out: list[dict] = [{"role": "system", "content": system}]
        images: list[dict] = []
        for message in messages:
            if message["role"] != "tool" and images:
                # Tool messages are text-only in Chat Completions; attach their images as a user turn.
                out.append({"role": "user", "content": [{"type": "text", "text": "Screenshot(s) from the tool results above:"},
                                                         *self._parts(images)]})
                images = []
            if message["role"] == "user":
                out.append({"role": "user", "content": self._parts(message["content"])})
            elif message["role"] == "assistant":
                entry: dict = {"role": "assistant", "content": message.get("text") or None}
                if message.get("tool_calls"):
                    entry["tool_calls"] = [{"id": c.id, "type": "function", "function": {
                        "name": c.name, "arguments": json.dumps(c.arguments)}} for c in message["tool_calls"]]
                out.append(entry)
            else:
                text = "\n".join(p["text"] for p in message["content"] if p["type"] == "text") or "(no text)"
                images += [p for p in message["content"] if p["type"] == "image"]
                out.append({"role": "tool", "tool_call_id": message["call_id"], "content": text})
        if images:
            out.append({"role": "user", "content": [{"type": "text", "text": "Screenshot(s) from the tool results above:"},
                                                     *self._parts(images)]})
        return out

    async def complete(self, system: str, messages: list[dict], tools: list[dict], max_tokens: int = 2048) -> Reply:
        body = {"model": self.model, "messages": self._messages(system, messages), "max_tokens": max_tokens}
        if tools:
            body["tools"] = [{"type": "function", "function": {
                "name": t["name"], "description": t["description"], "parameters": t["parameters"]}} for t in tools]
            body["tool_choice"] = "auto"
        headers = {"Authorization": f"Bearer {self.api_key}"} if self.api_key else {}
        data = await asyncio.to_thread(_post, self.base_url + "/chat/completions", headers, body, self.timeout)
        try:
            message = data["choices"][0]["message"]
        except (KeyError, IndexError, TypeError):
            raise ProviderError("The provider returned no message") from None
        calls = []
        for index, call in enumerate(message.get("tool_calls") or []):
            function = call.get("function", {})
            try:
                arguments = json.loads(function.get("arguments") or "{}")
            except ValueError:
                arguments = {"_unparsed": function.get("arguments", "")[:500]}
            calls.append(ToolCall(call.get("id") or f"call_{index}", function.get("name", ""),
                                  arguments if isinstance(arguments, dict) else {}))
        usage = data.get("usage") or {}
        return Reply(message.get("content") or "", calls, {"input_tokens": usage.get("prompt_tokens", 0),
                                                           "output_tokens": usage.get("completion_tokens", 0)})


class Anthropic:
    """Anthropic Messages API with tool use."""

    def __init__(self, base_url: str, api_key: str, model: str, timeout: float = 90):
        self.base_url, self.api_key, self.model, self.timeout = base_url, api_key, model, timeout

    @staticmethod
    def _parts(parts: list[dict]) -> list[dict]:
        return [{"type": "text", "text": p["text"]} if p["type"] == "text" else
                {"type": "image", "source": {"type": "base64", "media_type": p["media_type"], "data": p["data"]}}
                for p in parts]

    def _messages(self, messages: list[dict]) -> list[dict]:
        out: list[dict] = []
        for message in messages:
            if message["role"] == "user":
                out.append({"role": "user", "content": self._parts(message["content"])})
            elif message["role"] == "assistant":
                blocks = [{"type": "text", "text": message["text"]}] if message.get("text") else []
                blocks += [{"type": "tool_use", "id": c.id, "name": c.name, "input": c.arguments}
                           for c in message.get("tool_calls") or []]
                out.append({"role": "assistant", "content": blocks or [{"type": "text", "text": "…"}]})
            else:
                block = {"type": "tool_result", "tool_use_id": message["call_id"],
                         "content": self._parts(message["content"])}
                if out and out[-1]["role"] == "user" and out[-1]["content"] and out[-1]["content"][0].get("type") == "tool_result":
                    out[-1]["content"].append(block)
                else:
                    out.append({"role": "user", "content": [block]})
        return out

    async def complete(self, system: str, messages: list[dict], tools: list[dict], max_tokens: int = 2048) -> Reply:
        body = {"model": self.model, "system": system, "max_tokens": max_tokens, "messages": self._messages(messages)}
        if tools:
            body["tools"] = [{"name": t["name"], "description": t["description"], "input_schema": t["parameters"]}
                             for t in tools]
        headers = {"x-api-key": self.api_key, "anthropic-version": "2023-06-01"}
        data = await asyncio.to_thread(_post, self.base_url + "/messages", headers, body, self.timeout)
        text, calls = [], []
        for block in data.get("content") or []:
            if block.get("type") == "text":
                text.append(block.get("text", ""))
            elif block.get("type") == "tool_use":
                calls.append(ToolCall(block.get("id", ""), block.get("name", ""), block.get("input") or {}))
        usage = data.get("usage") or {}
        return Reply("\n".join(text), calls, {"input_tokens": usage.get("input_tokens", 0),
                                              "output_tokens": usage.get("output_tokens", 0)})


def client(config: CrewConfig, model: str | None = None):
    model = model or config.model
    if config.provider == "anthropic":
        return Anthropic(config.base_url, config.api_key, model)
    return OpenAICompatible(config.base_url, config.api_key, model)


async def check_connection(config: CrewConfig) -> dict:
    """A tiny tool-calling round trip, used by the desktop "Test connection" button."""
    tool = {"name": "confirm", "description": "Confirm the connection works.",
            "parameters": {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"]}}
    reply = await client(config).complete("You are a connectivity check. Call the confirm tool with ok=true.",
                                          [{"role": "user", "content": [{"type": "text", "text": "Check."}]}],
                                          [tool], max_tokens=200)
    return {"ok": True, "tool_calling": any(c.name == "confirm" for c in reply.tool_calls), "usage": reply.usage,
            **config.public()}
