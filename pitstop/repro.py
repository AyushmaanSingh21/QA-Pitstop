"""Portable Playwright reproductions generated from validated oracles.

Scripts come from a fixed template. Every operator-supplied value is emitted as
a Python ``repr`` literal, so page text or requirement wording can never become
executable code. Exit status: 0 the oracle holds, 1 the defect reproduced,
2 a prerequisite was unavailable.
"""
from __future__ import annotations

from .contracts import Suite, local_origin
from .dsl import (Add, Assertion, Capture, Click, Fill, Multiply, Navigate, OracleSpec, Reload, Resize,
                  Subtract, Value, Var, WaitFor, describe_assertion, operands)

RUNTIME = r'''
import re
import sys
from decimal import Decimal, localcontext

from playwright.sync_api import expect, sync_playwright

NUMBER = re.compile(r"^-?(?:[0-9]{1,14}|[0-9]{1,3}(?:,[0-9]{3}){1,4})(?:\.[0-9]{1,6})?$")


class Blocked(Exception):
    pass


def num(value):
    if isinstance(value, Decimal):
        return value
    text = str(value).strip()
    if text[:1] in "$€£₹¥":
        text = text[1:].strip()
    if not NUMBER.fullmatch(text):
        raise Blocked(f"{value!r} is not a plain decimal value")
    return Decimal(text.replace(",", ""))


def locate(page, target):
    if isinstance(target, str):
        return page.get_by_test_id(target)
    if "role" in target:
        return page.get_by_role(target["role"], name=target["name"], exact=True)
    if "label" in target:
        return page.get_by_label(target["label"], exact=True)
    return page.get_by_text(target["text"], exact=True)


def unique(page, test_id):
    target = locate(page, test_id)
    if target.count() != 1 or not target.is_visible():
        raise Blocked(f"{test_id} was missing, duplicated or hidden")
    return target


def presence(page, target):
    found = locate(page, target)
    try:
        expect(found.first).to_be_visible(timeout=2000)
    except AssertionError:
        return "missing"
    if found.count() > 1:
        raise Blocked(f"{target} matched more than one element")
    return "visible"


def read(page, test_id):
    target = unique(page, test_id)
    if target.evaluate("e => e instanceof HTMLInputElement || e instanceof HTMLTextAreaElement"):
        return target.input_value()
    return target.inner_text().strip()


def click(page, test_id, base):
    target = unique(page, test_id)
    kind = target.evaluate("""e => {
      if (e.tagName === 'BUTTON' && e.type === 'button' && !e.form) return 'button';
      if (e.tagName === 'A' && e.href) return 'link:' + e.href;
      if (e.form || (e.tagName === 'BUTTON' && e.type === 'submit') || (e.tagName === 'INPUT' && ['submit', 'image'].includes(e.type))) return 'submit';
      return 'control';
    }""")
    if kind.startswith('link:') and not kind[5:].startswith(base + '/') and kind[5:] != base:
        raise Blocked(f"{test_id} leaves the inspected origin")
    if kind == 'submit' and not ALLOW_SUBMIT:
        raise Blocked(f"{test_id} submits a form")
    if not target.is_enabled():
        raise Blocked(f"{test_id} is disabled")
    target.click()
    if kind.startswith('link:') or kind == 'submit':
        try:
            page.wait_for_load_state('load', timeout=5000)
        except Exception:
            pass


def holds(operator, actual, expected, tolerance):
    if operator in ("contains", "not_contains"):
        return (str(expected) in str(actual)) == (operator == "contains")
    if isinstance(actual, Decimal) or isinstance(expected, Decimal):
        actual, expected = num(actual), num(expected)
        if operator in ("equals", "not_equals"):
            return (abs(actual - expected) <= Decimal(tolerance or "0")) == (operator == "equals")
    return {"equals": actual == expected, "not_equals": actual != expected,
            "greater_than": actual > expected, "greater_or_equal": actual >= expected,
            "less_than": actual < expected, "less_or_equal": actual <= expected}[operator]
'''


def expr(e) -> str:
    if isinstance(e, Var):
        return f"v[{e.var!r}]"
    if isinstance(e, Value):
        return repr(e.value)
    symbol = "+" if isinstance(e, Add) else "-" if isinstance(e, Subtract) else "*"
    assert isinstance(e, (Add, Subtract, Multiply))
    left, right = operands(e)
    return f"(num({expr(left)}) {symbol} num({expr(right)}))"


def target(t) -> str:
    """A Python literal for a DSL target: a test ID string or a plain dict."""
    return repr(t if isinstance(t, str) else t.model_dump())


def step(s) -> list[str]:
    match s:
        case Capture() if s.kind == "presence":
            return [f"v[{s.save_as!r}] = presence(page, {target(s.target)})"]
        case Capture():
            reader = f"read(page, {target(s.target)})"
            return [f"v[{s.save_as!r}] = {'num(' + reader + ')' if s.kind == 'number' else reader}"]
        case Click():
            return [f"click(page, {target(s.target)}, base)"]
        case Fill():
            return [f"unique(page, {target(s.target)}).fill({s.value!r})"]
        case Navigate():
            return [f"response = page.goto(base + {s.path!r}, wait_until='load')",
                    "if response is None or not response.ok: raise Blocked('navigation failed')"]
        case Reload():
            return ["response = page.reload(wait_until='load')",
                    "if response is None or not response.ok: raise Blocked('reload failed')"]
        case Resize():
            return [f"page.set_viewport_size({{'width': {s.width}, 'height': 812}})"]
        case WaitFor():
            return [f"expect(locate(page, {target(s.target)})).to_be_visible(visible={s.state == 'visible'}, timeout=2000)"]
    raise ValueError("Unsupported step")


def assertion(index: int, a: Assertion) -> list[str]:
    return [f"actual, expected = {expr(a.actual)}, {expr(a.expected)}",
            f"if not holds({a.operator!r}, actual, expected, {a.tolerance!r}):",
            f"    violations.append({describe_assertion(a)!r} + ' actual=' + str(actual) + ' expected=' + str(expected))"]


def reproduction(suite: Suite, spec: OracleSpec) -> str:
    allow_submit = suite.tier >= 2
    origin = local_origin(suite.url)
    entry = suite.url[len(origin):] if suite.url.startswith(origin) else "/"
    body = [f"response = page.goto(base + {entry!r}, wait_until='load')",
            "if response is None or not response.ok: raise Blocked('entry document failed')"]
    for s in spec.steps:
        body += step(s)
    body.append("with localcontext() as ctx:")
    body.append("    ctx.prec = 42")
    for index, a in enumerate(spec.assertions):
        body += ["    " + line for line in assertion(index, a)]

    def comment(text: str) -> str:
        return "# " + " ".join(text.split())

    header = "\n".join([
        comment(f"Reproduction for oracle {spec.id} (v{spec.version}, {spec.source})."),
        comment(f"Requirement: {spec.requirement}"),
        comment("Generated by PitStop QA from a validated oracle. Usage: python this_file.py [base_url]"),
        comment("Exit 0 = holds, 1 = defect reproduced, 2 = prerequisite unavailable."),
        comment("Reset the application to the same starting data before each run."),
    ])
    lines = [header, RUNTIME, f"ALLOW_SUBMIT = {allow_submit!r}", "", "", "def main():",
             f"    base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else {origin!r}",
             "    sys.stdout.reconfigure(errors='replace')",
             "    v, violations = {}, []",
             "    with sync_playwright() as driver:",
             "        browser = driver.chromium.launch()",
             "        page = browser.new_page(viewport={'width': 1440, 'height': 812})",
             "        page.set_default_timeout(2000)",
             "        try:",
             *("            " + line for line in body),
             "        except Blocked as reason:",
             "            print('BLOCKED:', reason)",
             "            return 2",
             "        finally:",
             "            browser.close()",
             "    for violation in violations:",
             "        print('VIOLATED:', violation)",
             "    print('REPRODUCED' if violations else 'HOLDS')",
             "    return 1 if violations else 0",
             "", "", "if __name__ == '__main__':", "    sys.exit(main())", ""]
    return "\n".join(lines)
