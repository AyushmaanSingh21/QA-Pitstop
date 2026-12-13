"""The Crew Chief and specialists: plan, explore, propose. The engine still decides every outcome."""
from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from pathlib import Path

from playwright.async_api import Browser, Error

from ..browser import session
from ..contracts import Check, Suite, local_origin
from ..dsl import OracleSpec, describe, describe_assertion
from ..secrets import redact
from .providers import CrewConfig, ProviderError, client
from .roles import ROLES, TIER_TEXT, compose
from .runtime import Budget, run_loop
from .tools import Toolbox, text, untrusted

SPECIALISTS = ("wrench", "scout", "polish", "locksmith")

PLAN_TOOL = {"name": "submit_plan", "description": "Submit the inspection plan as contract cards.", "parameters": {
    "type": "object", "properties": {
        "focus": {"type": "string", "description": "One sentence: what matters most for this owner."},
        "cards": {"type": "array", "items": {"type": "object", "properties": {
            "owner": {"type": "string", "enum": list(SPECIALISTS)},
            "objective": {"type": "string"},
            "start_path": {"type": "string"},
            "done_when": {"type": "string"}}, "required": ["owner", "objective", "start_path", "done_when"]}},
        "questions": {"type": "array", "items": {"type": "string"}}},
    "required": ["focus", "cards"]}}
SUMMARY_TOOL = {"name": "submit_summary", "description": "Explain the results to a non-expert owner.", "parameters": {
    "type": "object", "properties": {
        "headline": {"type": "string"},
        "explanations": {"type": "array", "items": {"type": "object", "properties": {
            "check_id": {"type": "string"}, "explanation": {"type": "string"}},
            "required": ["check_id", "explanation"]}}},
    "required": ["headline", "explanations"]}}


@dataclass
class Card:
    owner: str
    objective: str
    start_path: str
    done_when: str


def oracle_check(spec: OracleSpec, path: str, role: str) -> Check:
    return Check(id=f"oracle-{spec.id}", owner=role, title=spec.title, path=path,
                 expected=f"{spec.requirement} [{spec.source.replace('_', ' ')}, proposed by {role}]",
                 steps=[f"Open {path} in a new browser context.", *map(describe, spec.steps),
                        *map(describe_assertion, spec.assertions)],
                 severity=spec.severity, stateful=spec.mutates, proposed_by=role)


class Crew:
    def __init__(self, config: CrewConfig, emit, suite: Suite, browser: Browser, evidence: Path, project=None):
        self.config, self.emit, self.suite, self.browser = config, emit, suite, browser
        self.evidence, self.project = evidence, project
        self.origin = local_origin(suite.url)
        self.budget = Budget(config.token_budget)
        self.questions: list[str] = []

    def context(self, recon: dict, planned: list[Check]) -> str:
        pages = recon.get("pages") or {}
        lines = [f"Owner's goal: {redact(self.suite.goal)}",
                 f"Site under test: {self.origin} (entry {self.suite.url[len(self.origin):] or '/'})",
                 f"Permission tier: {self.suite.tier} — {TIER_TEXT[self.suite.tier]}",
                 f"Project folder granted: {'yes' if self.project is not None else 'no'}"]
        if self.project is not None:
            lines.append("Detected stack: " + (", ".join(self.project.stack()) or "unknown"))
        if recon.get("dev_server"):
            lines.append(f"Development server: {recon['dev_server']}")
        lines.append("Pages discovered:")
        for path, facts in list(pages.items())[:10]:
            forms = ", ".join(f"{f['method'].upper()} form ({f['fields']} fields{', password' if f['password'] else ''})"
                              for f in facts.get("forms", [])) or "no forms"
            lines.append(f"- {path} “{redact(facts.get('title', ''))[:60]}”: {forms}; API calls: "
                         f"{', '.join(facts.get('api', [])[:4]) or 'none'}")
        lines.append("Already scheduled deterministic checks: " + "; ".join(c.title for c in planned[:40]))
        return "\n".join(lines)

    async def _entry_view(self) -> list[dict]:
        parts: list[dict] = []
        try:
            async with session(self.browser, self.suite) as (page, _):
                await page.goto(self.suite.url, wait_until="load", timeout=8000)
                try:
                    await page.wait_for_load_state("networkidle", timeout=2000)
                except Error:
                    pass
                body = await page.evaluate("() => document.body ? document.body.innerText.slice(0, 1500) : ''")
                parts += text(untrusted("entry page text", body))
                if self.config.vision:
                    shot = await page.screenshot(type="jpeg", quality=55, timeout=4000)
                    (self.evidence / "agent-foreman-1.jpg").write_bytes(shot)
                    self.emit("tool.called", "Crew Chief studied the entry page", None, screenshot="agent-foreman-1.jpg")
                    parts.append({"type": "image", "media_type": "image/jpeg", "data": base64.b64encode(shot).decode()})
        except Error:
            pass
        return parts

    async def plan(self, recon: dict, planned: list[Check]) -> list[Card]:
        system, ref = compose("crew_chief.md", self.context(recon, planned))
        opening = text("Plan the crew's exploratory work for this inspection. Call submit_plan once.")
        opening += await self._entry_view()
        model = client(self.config, self.config.chief_model)
        messages = [{"role": "user", "content": opening}]
        for _ in range(2):
            try:
                reply = await model.complete(system, messages, [PLAN_TOOL], max_tokens=2500)
            except ProviderError as error:
                self.emit("plan.created", f"Crew Chief unavailable ({error}); running the deterministic plan.", None)
                return []
            self.budget.add(reply.usage)
            call = next((c for c in reply.tool_calls if c.name == "submit_plan"), None)
            if call:
                break
            messages += [{"role": "assistant", "text": reply.text, "tool_calls": reply.tool_calls},
                         {"role": "user", "content": text("Call submit_plan now.")}]
        else:
            self.emit("plan.created", "Crew Chief returned no plan; running the deterministic plan.", None)
            return []
        cards: list[Card] = []
        known = set((recon.get("pages") or {}).keys()) | {self.suite.url[len(self.origin):] or "/"}
        per_role: dict[str, int] = {}
        for raw in (call.arguments.get("cards") or [])[:6]:
            if not isinstance(raw, dict) or raw.get("owner") not in SPECIALISTS or raw["owner"] not in self.suite.mechanics:
                continue
            path = str(raw.get("start_path") or "/")
            if not re.fullmatch(r"/(?!/)[^\s?#\\]*", path):
                continue
            if path not in known:
                path = self.suite.url[len(self.origin):] or "/"
            if per_role.get(raw["owner"], 0) >= 2:
                continue
            per_role[raw["owner"]] = per_role.get(raw["owner"], 0) + 1
            cards.append(Card(raw["owner"], redact(str(raw.get("objective", "")))[:300], path,
                              redact(str(raw.get("done_when", "")))[:300]))
        for question in (call.arguments.get("questions") or [])[:4]:
            if isinstance(question, str) and question.strip():
                self.emit("question.asked", "Crew Chief asked: " + redact(question)[:300], None,
                          question=redact(question)[:400])
        focus = redact(str(call.arguments.get("focus", "")))[:300]
        self.emit("plan.created", f"Crew Chief dispatched {len(cards)} card(s). {focus}".strip(), None,
                  cards=[c.__dict__ for c in cards], prompt=ref)
        return cards

    async def explore(self, card: Card, recon: dict, planned: list[Check]) -> tuple[list[OracleSpec], str]:
        spec = ROLES[card.owner]
        contract = "\n".join([
            f"OBJECTIVE: {card.objective}",
            "EXPECTED OUTPUT: up to three executable oracles via propose_check, notes via record_note, then finish.",
            f"TOOLS: {', '.join(sorted(spec.tools - ({'list_files', 'search_code', 'read_file'} if self.project is None else set())))}",
            f"BOUNDARIES: only {self.origin}; tier {self.suite.tier} ({TIER_TEXT[self.suite.tier]}); "
            f"at most {spec.max_steps} steps; never use real credentials.",
            f"DONE WHEN: {card.done_when}",
            f"START: {card.start_path}",
        ])
        system, ref = compose(spec.prompt, self.context(recon, planned), contract)
        self.emit("agent.working", f"{card.owner.capitalize()}: {card.objective}", card.owner, prompt=ref)
        async with session(self.browser, self.suite) as (page, _):
            try:
                await page.goto(self.origin + card.start_path, wait_until="load", timeout=8000)
            except Error:
                pass
            toolbox = Toolbox(card.owner, spec.tools, page, self.origin, self.suite.tier, evidence=self.evidence,
                              emit=lambda kind, msg, **p: self.emit(kind, msg, card.owner, **p),
                              project=self.project, vision=self.config.vision)
            opening = text("Your assignment starts now. Here is the start page:")
            opening += await toolbox.t_observe_page()
            ended = await run_loop(client(self.config), system, opening, toolbox, spec.max_steps, self.budget)
        summary = toolbox.finished or ended
        self.emit("browser.action", f"{card.owner.capitalize()} finished exploring: {summary}", card.owner)
        return toolbox.proposals, summary

    async def summarize(self, report: dict) -> dict | None:
        relevant = [c for c in report["checks"] if c["result"] in ("failed", "inconclusive")][:25]
        if not relevant or self.budget.exhausted:
            return None
        lines = [f"- {c['id']}: {c['title']} ({c['result']}, {c.get('severity')}) — {redact(c['actual'])[:300]}"
                 for c in relevant]
        system, _ = compose("crew_chief.md", f"Owner's goal: {redact(self.suite.goal)}")
        try:
            reply = await client(self.config, self.config.chief_model).complete(
                system, [{"role": "user", "content": text("Engine results to explain (only use these IDs):\n"
                                                           + "\n".join(lines) + "\nCall submit_summary.")}],
                [SUMMARY_TOOL], max_tokens=2000)
        except ProviderError:
            return None
        self.budget.add(reply.usage)
        call = next((c for c in reply.tool_calls if c.name == "submit_summary"), None)
        if not call:
            return None
        ids = {c["id"] for c in relevant}
        explanations = [{"check_id": e["check_id"], "explanation": redact(str(e.get("explanation", "")))[:600]}
                        for e in call.arguments.get("explanations") or []
                        if isinstance(e, dict) and e.get("check_id") in ids]
        return {"headline": redact(str(call.arguments.get("headline", "")))[:400], "explanations": explanations,
                "written_by": f"{self.config.provider} {self.config.chief_model}"}
