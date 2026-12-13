"""Typed tools for crew members. Every call passes one gate in ``Toolbox.call``.

The page and project content returned to a model is redacted and wrapped as
untrusted data. Tools never execute model-written code: the only JavaScript run
in the page is the fixed element collector below.
"""
from __future__ import annotations

import base64
import json
import re
from pathlib import Path

from playwright.async_api import Error, Page
from pydantic import ValidationError

from ..contracts import local_origin
from ..dsl import CLICK_KIND, FILLABLE, OracleSpec
from ..secrets import redact


class Refused(Exception):
    """The gate or a tool refused the call; the message is returned to the model."""


COLLECT = """(index) => {
  const sel = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],' +
              '[role=tab],[role=menuitem],[role=checkbox],[role=switch],[contenteditable=true]';
  const found = [];
  for (const e of document.querySelectorAll(sel)) {
    if (found.length >= 80) break;
    if (e.checkVisibility && !e.checkVisibility()) continue;
    found.push(e);
  }
  if (index !== null) return found[index] || null;
  const tags = {A: 'link', BUTTON: 'button', SELECT: 'combobox', TEXTAREA: 'textbox', SUMMARY: 'button'};
  const inputs = {checkbox: 'checkbox', radio: 'radio', submit: 'button', button: 'button', search: 'searchbox'};
  return {
    url: location.pathname + location.search, title: document.title,
    elements: found.map(e => {
      const role = e.getAttribute('role') || tags[e.tagName] || (e.tagName === 'INPUT' ? (inputs[e.type] || 'textbox') : 'generic');
      const label = e.labels && e.labels[0] ? e.labels[0].innerText : '';
      const name = (e.getAttribute('aria-label') || label || e.innerText || e.getAttribute('placeholder') ||
                    (e.tagName === 'INPUT' && e.type !== 'password' ? e.value : '') || e.getAttribute('title') || '')
                   .trim().replace(/\\s+/g, ' ').slice(0, 80);
      return {role, name, type: e.type || '', href: e.tagName === 'A' ? e.getAttribute('href') : null, disabled: !!e.disabled};
    }),
    headings: [...document.querySelectorAll('h1,h2,h3')].slice(0, 15).map(h => h.tagName.toLowerCase() + ' ' + h.innerText.trim().slice(0, 80)),
    text: (document.body ? document.body.innerText : '').replace(/\\n{3,}/g, '\\n\\n').slice(0, 2500),
  };
}"""


def untrusted(source: str, text: str) -> str:
    safe = redact(text).replace("</untrusted", "<\\/untrusted")
    return f'<untrusted source="{source}">\n{safe}\n</untrusted>'


def text(value: str) -> list[dict]:
    return [{"type": "text", "text": value}]


def schema(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": properties, "required": required}


ORACLE_HELP = ("The oracle as a JSON string. Shape: {\"version\":1,\"id\":\"cart-total\",\"title\":\"…\","
               "\"requirement\":\"…\",\"source\":\"user_goal|specification|technical_invariant\",\"severity\":"
               "\"High|Medium|Low\",\"steps\":[{\"action\":\"capture\",\"target\":{\"role\":\"heading\",\"name\":\"…\"},"
               "\"save_as\":\"x\",\"kind\":\"presence\"}, {\"action\":\"click\",\"target\":{\"role\":\"button\",\"name\":\"…\"}},"
               " {\"action\":\"fill\",\"target\":{\"label\":\"Email\"},\"value\":\"…\"}, {\"action\":\"navigate\",\"path\":\"/x\"}],"
               "\"assertions\":[{\"operator\":\"equals\",\"actual\":{\"var\":\"x\"},\"expected\":{\"value\":\"visible\"}}]}")

SPECS = {
    "observe_page": ("Look at the current page: numbered interactive elements, headings, visible text and a "
                     "screenshot. Use the numbers as refs for click/type_text/select_option.",
                     schema({"full_page": {"type": "boolean", "description": "Capture the whole page height."}}, [])),
    "navigate": ("Open a page on the approved site by local path, e.g. /pricing.",
                 schema({"path": {"type": "string"}}, ["path"])),
    "click": ("Click element number `ref` from the latest observe_page.",
              schema({"ref": {"type": "integer"}}, ["ref"])),
    "type_text": ("Type test data into text field number `ref`. Never use real credentials.",
                  schema({"ref": {"type": "integer"}, "text": {"type": "string"}}, ["ref", "text"])),
    "select_option": ("Choose an option by its visible label in select element number `ref`.",
                      schema({"ref": {"type": "integer"}, "label": {"type": "string"}}, ["ref", "label"])),
    "set_viewport": ("Resize the browser, e.g. 375 for phones, 768 tablets, 1440 desktop.",
                     schema({"width": {"type": "integer"}}, ["width"])),
    "list_files": ("List files in a folder of the granted project (read-only).",
                   schema({"folder": {"type": "string", "description": "Relative folder, empty for the root."}}, [])),
    "search_code": ("Search the granted project for plain text; returns file:line matches.",
                    schema({"query": {"type": "string"}}, ["query"])),
    "read_file": ("Read up to 200 lines of a project file (secrets are redacted).",
                  schema({"path": {"type": "string"}, "start_line": {"type": "integer"}}, ["path"])),
    "propose_check": ("Propose an executable oracle. The engine validates it, runs it in fresh browsers and only "
                      "a reproduced failure becomes a finding. Returns validation errors to fix.",
                      schema({"oracle_json": {"type": "string", "description": ORACLE_HELP}}, ["oracle_json"])),
    "record_note": ("Record a labelled observation that cannot be asserted (UX friction, a code smell).",
                    schema({"title": {"type": "string"}, "detail": {"type": "string"},
                            "kind": {"type": "string", "enum": ["ux", "observation"]},
                            "where": {"type": "string", "description": "Page path or file:line."}},
                           ["title", "detail", "kind"])),
    "ask_owner": ("Ask the owner a question that blocks a firm answer (shown in the report).",
                  schema({"question": {"type": "string"}}, ["question"])),
    "finish": ("End your assignment with a one-sentence summary.",
               schema({"summary": {"type": "string"}}, ["summary"])),
}


class Toolbox:
    def __init__(self, role: str, allowed: frozenset, page: Page, origin: str, tier: int, *, evidence: Path,
                 emit, project=None, vision: bool = True, max_proposals: int = 3):
        self.role, self.page, self.origin, self.tier = role, page, origin, tier
        self.allowed = allowed if project is not None else allowed - {"list_files", "search_code", "read_file"}
        self.evidence, self.emit, self.project, self.vision = evidence, emit, project, vision
        self.max_proposals = max_proposals
        self.proposals: list[OracleSpec] = []
        self.notes: list[dict] = []
        self.finished: str | None = None
        self.views = 0
        self.elements: list[dict] = []

    def specs(self) -> list[dict]:
        return [{"name": name, "description": SPECS[name][0], "parameters": SPECS[name][1]}
                for name in SPECS if name in self.allowed]

    async def call(self, name: str, arguments: dict) -> list[dict]:
        if name not in self.allowed:
            raise Refused(f"{name} is not one of your tools.")
        handler = getattr(self, "t_" + name)
        try:
            return await handler(**{k: v for k, v in arguments.items() if not k.startswith("_")})
        except TypeError as error:
            raise Refused(f"Bad arguments for {name}: {error}") from None

    async def _settle(self):
        try:
            await self.page.wait_for_load_state("load", timeout=4000)
            await self.page.wait_for_load_state("networkidle", timeout=1500)
        except Error:
            pass

    async def t_observe_page(self, full_page: bool = False) -> list[dict]:
        data = await self.page.evaluate(COLLECT, None)
        self.elements = data["elements"]
        lines = [f"Page {data['url']} · title “{redact(data['title'])}” · viewport "
                 f"{self.page.viewport_size['width'] if self.page.viewport_size else '?'}px"]
        lines.append("Interactive elements (ref · role · name):")
        lines += [f"[{i}] {e['role']} “{e['name']}”" + (f" → {e['href']}" if e["href"] else "")
                  + (" (disabled)" if e["disabled"] else "") for i, e in enumerate(data["elements"])]
        lines.append("Headings: " + "; ".join(data["headings"]))
        parts = text(untrusted(f"page {data['url']}", "\n".join(lines) + "\n\nVisible text:\n" + data["text"]))
        self.views += 1
        name = f"agent-{self.role}-{self.views}.jpg"
        try:
            height = await self.page.evaluate("() => document.documentElement.scrollHeight")
            width = self.page.viewport_size["width"] if self.page.viewport_size else 1440
            shot = await self.page.screenshot(
                type="jpeg", quality=60, timeout=4000, animations="disabled", full_page=full_page,
                clip={"x": 0, "y": 0, "width": width, "height": min(height, 3000)} if full_page else None,
                mask=[self.page.locator("input[type=password],[data-private]")])
            (self.evidence / name).write_bytes(shot)
            self.emit("tool.called", f"{self.role.capitalize()} looked at {data['url']}", screenshot=name)
            if self.vision:
                parts.append({"type": "image", "media_type": "image/jpeg", "data": base64.b64encode(shot).decode()})
        except Error:
            self.emit("tool.called", f"{self.role.capitalize()} looked at {data['url']}")
        return parts

    async def _element(self, ref: int):
        if not isinstance(ref, int) or not 0 <= ref < len(self.elements):
            raise Refused("Unknown ref. Call observe_page and use one of its numbers.")
        handle = await self.page.evaluate_handle(COLLECT, ref)
        element = handle.as_element()
        if element is None:
            raise Refused("The page changed. Call observe_page again.")
        return element

    async def t_click(self, ref: int) -> list[dict]:
        element = await self._element(ref)
        kind = await element.evaluate(CLICK_KIND)
        if kind.startswith("link:"):
            try:
                same = local_origin(kind[5:]) == self.origin
            except ValueError:
                same = False
            if not same:
                raise Refused("That link leaves the approved site.")
        elif kind == "submit" and self.tier < 2:
            raise Refused("That control submits a form; this inspection is not allowed to submit forms. "
                          "Record a note instead.")
        try:
            await element.click(timeout=3000)
        except Error as error:
            raise Refused(f"Click failed: {str(error).splitlines()[0][:160]}") from None
        await self._settle()
        self.emit("tool.called", f"{self.role.capitalize()} clicked “{self.elements[ref]['name'][:60]}”")
        return text(f"Clicked [{ref}]. Now on {self.page.url.replace(self.origin, '')}. Observe to see the result.")

    async def t_type_text(self, ref: int, text_value: str | None = None, **kwargs) -> list[dict]:
        value = text_value if text_value is not None else kwargs.get("text")
        if not isinstance(value, str) or len(value) > 200:
            raise Refused("Provide `text` of at most 200 characters.")
        if self.tier < 1:
            raise Refused("Typing is not allowed at the observe-only tier.")
        element = await self._element(ref)
        ok = await element.evaluate("(e, ok) => e instanceof HTMLTextAreaElement || e.isContentEditable || "
                                    "(e instanceof HTMLInputElement && (ok.includes(e.type) || e.type === 'password'))",
                                    sorted(FILLABLE | {"text"}))
        if not ok:
            raise Refused("That element is not a text field.")
        await element.fill(value, timeout=3000)
        self.emit("tool.called", f"{self.role.capitalize()} typed into “{self.elements[ref]['name'][:60]}”")
        return text(f"Typed into [{ref}].")

    async def t_select_option(self, ref: int, label: str) -> list[dict]:
        element = await self._element(ref)
        try:
            await element.select_option(label=label, timeout=3000)
        except Error as error:
            raise Refused(f"Could not select: {str(error).splitlines()[0][:160]}") from None
        await self._settle()
        return text(f"Selected “{label}” in [{ref}].")

    async def t_navigate(self, path: str) -> list[dict]:
        if not isinstance(path, str) or not re.fullmatch(r"/(?!/)[^\s\\]*", path):
            raise Refused("Use a local path that starts with a single /.")
        try:
            response = await self.page.goto(self.origin + path, wait_until="load", timeout=8000)
        except Error as error:
            raise Refused(f"Navigation failed: {str(error).splitlines()[0][:160]}") from None
        await self._settle()
        self.emit("tool.called", f"{self.role.capitalize()} opened {path}")
        return text(f"Opened {path} (HTTP {response.status if response else 'unknown'}). Observe to see it.")

    async def t_set_viewport(self, width: int) -> list[dict]:
        if not isinstance(width, int) or not 320 <= width <= 1920:
            raise Refused("Width must be between 320 and 1920.")
        await self.page.set_viewport_size({"width": width, "height": 812})
        return text(f"Viewport is now {width}px wide.")

    def _project(self):
        if self.project is None:
            raise Refused("No project folder was granted.")
        return self.project

    async def t_list_files(self, folder: str = "") -> list[dict]:
        project = self._project()
        prefix = folder.strip("/") + "/" if folder.strip("/") else ""
        entries = sorted({rel[len(prefix):].split("/")[0] + ("/" if "/" in rel[len(prefix):] else "")
                          for rel in project.files if rel.startswith(prefix)})
        return text("\n".join(entries[:200]) or "(empty or unknown folder)")

    async def t_search_code(self, query: str) -> list[dict]:
        project = self._project()
        if not isinstance(query, str) or not 2 <= len(query) <= 100:
            raise Refused("Query must be 2–100 characters.")
        hits = []
        for rel, body in project.files.items():
            for number, line in enumerate(body.splitlines(), 1):
                if query.lower() in line.lower():
                    hits.append(f"{rel}:{number}: {line.strip()[:160]}")
                    if len(hits) >= 50:
                        break
            if len(hits) >= 50:
                break
        self.emit("tool.called", f"{self.role.capitalize()} searched the code for “{query[:40]}”")
        return text(untrusted("project search", "\n".join(hits) or "No matches."))

    async def t_read_file(self, path: str, start_line: int = 1) -> list[dict]:
        project = self._project()
        rel = str(path).strip().lstrip("/").replace("\\", "/")
        if rel not in project.files:
            raise Refused("Unknown file. Use list_files or search_code to find paths.")
        lines = project.files[rel].splitlines()
        start = max(1, int(start_line or 1))
        chunk = "\n".join(f"{n}: {line}" for n, line in enumerate(lines[start - 1:start + 199], start))
        self.emit("tool.called", f"{self.role.capitalize()} read {rel}")
        return text(untrusted(f"file {rel}", chunk) + (f"\n(file has {len(lines)} lines)" if len(lines) > start + 199 else ""))

    async def t_propose_check(self, oracle_json: str) -> list[dict]:
        if len(self.proposals) >= self.max_proposals:
            raise Refused(f"You already proposed {self.max_proposals} checks. Call finish.")
        try:
            data = json.loads(oracle_json) if isinstance(oracle_json, str) else oracle_json
            if not isinstance(data, dict):
                raise ValueError("The oracle must be a JSON object")
            data["id"] = re.sub(r"[^a-z0-9-]", "-", f"{self.role}-{data.get('id', 'check')}".lower())[:48].strip("-")
            spec = OracleSpec.model_validate(data)
        except ValidationError as error:
            problems = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in error.errors()[:4])
            raise Refused(f"Oracle rejected by the validator: {problems}") from None
        except ValueError as error:
            raise Refused(f"Oracle rejected: {error}") from None
        if spec.source in ("approved_business_rule", "regression_test"):
            raise Refused("Use source user_goal, specification or technical_invariant; only the owner can approve "
                          "business rules.")
        if any(p.id == spec.id for p in self.proposals):
            raise Refused("You already proposed a check with that id.")
        self.proposals.append(spec)
        self.emit("tool.called", f"{self.role.capitalize()} proposed a check: {spec.title}")
        return text(f"Accepted “{spec.title}” for engine verification ({len(spec.steps)} steps).")

    async def t_record_note(self, title: str, detail: str, kind: str = "observation", where: str = "") -> list[dict]:
        note = {"role": self.role, "title": redact(str(title))[:160], "detail": redact(str(detail))[:800],
                "kind": "ux" if kind == "ux" else "observation", "where": redact(str(where))[:200]}
        self.notes.append(note)
        self.emit("agent.note", f"{self.role.capitalize()} noted: {note['title']}", note=note)
        return text("Noted.")

    async def t_ask_owner(self, question: str) -> list[dict]:
        question = redact(str(question))[:400]
        self.emit("question.asked", f"{self.role.capitalize()} asked: {question}", question=question)
        return text("Question recorded for the owner. Continue with what you can test.")

    async def t_finish(self, summary: str) -> list[dict]:
        self.finished = redact(str(summary))[:400]
        return text("Assignment closed.")
