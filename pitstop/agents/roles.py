"""Crew roles: which prompt, which tools and how many steps each specialist gets."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path

PROMPTS = Path(__file__).resolve().parent / "prompts"
OUTPUT = frozenset({"propose_check", "record_note", "ask_owner", "finish"})
BROWSE = frozenset({"observe_page", "navigate", "click", "set_viewport"})
PROJECT = frozenset({"list_files", "search_code", "read_file"})
TIER_TEXT = {0: "observe only (no clicks that submit forms, no typing)", 1: "interact with non-submitting controls",
             2: "submit forms with test data", 3: "submit forms and run engine-built security probes"}


@dataclass(frozen=True)
class RoleSpec:
    id: str
    prompt: str
    tools: frozenset
    max_steps: int


ROLES = {
    "wrench": RoleSpec("wrench", "wrench.md", BROWSE | {"type_text", "select_option"} | OUTPUT, 18),
    "scout": RoleSpec("scout", "scout.md", BROWSE | {"type_text", "select_option"} | OUTPUT, 18),
    "polish": RoleSpec("polish", "polish.md", BROWSE | OUTPUT, 14),
    "locksmith": RoleSpec("locksmith", "locksmith.md", BROWSE | PROJECT | OUTPUT, 16),
}


def load(name: str) -> tuple[dict, str]:
    text = (PROMPTS / name).read_text(encoding="utf-8")
    meta: dict = {}
    if text.startswith("---"):
        head, text = text[3:].split("---", 1)
        for line in head.strip().splitlines():
            key, _, value = line.partition(":")
            meta[key.strip()] = value.strip()
    return meta, text.strip()


def compose(prompt_file: str, context: str, contract: str = "") -> tuple[str, str]:
    """Layered system prompt: shared protocol, role brief, run context, then the task contract.

    Returns the prompt and a reference such as ``wrench@1#3fa2…`` recorded in the ledger.
    """
    protocol_meta, protocol = load("_protocol.md")
    meta, brief = load(prompt_file)
    parts = [protocol, brief, "## Run context\n\n" + context]
    if contract:
        parts.append("## Your contract\n\n" + contract)
    system = "\n\n".join(parts)
    digest = hashlib.sha256(system.encode()).hexdigest()[:10]
    return system, f"{meta.get('id')}@{meta.get('version')}+protocol@{protocol_meta.get('version')}#{digest}"
