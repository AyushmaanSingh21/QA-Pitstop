"""Version-one executable oracle language.

Oracles are typed JSON validated before execution and interpreted here. Nothing
is evaluated as code. Targets are stable ``data-testid`` identities; a missing,
duplicated or hidden target blocks the check instead of falling back to another
element, so retries never assert against a different interaction.
"""

from __future__ import annotations

import re
from decimal import Decimal, InvalidOperation, localcontext
from typing import Annotated, Literal, Union

from playwright.async_api import Locator, Page, expect

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


Label = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]

Name = Annotated[str, StringConstraints(pattern=r"^[a-z][a-z0-9_]{0,39}$")]
TestId = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_.:-]{1,80}$")]
# "presence" records "visible" or "missing" instead of blocking, so an expected
# element that never appears becomes a failed assertion.
Kind = Literal["number", "text", "presence"]
AriaRole = Literal["button", "link", "heading", "textbox", "searchbox", "checkbox", "radio", "combobox",
                   "listbox", "option", "tab", "tabpanel", "menuitem", "dialog", "alert", "status", "img",
                   "navigation", "main", "region", "row", "cell", "list", "listitem", "switch",
                   "progressbar", "table", "form", "banner", "contentinfo", "article", "spinbutton"]
MAX_DEPTH = 4
NUMBER = re.compile(r"^-?(?:[0-9]{1,14}|[0-9]{1,3}(?:,[0-9]{3}){1,4})(?:\.[0-9]{1,6})?$")
CURRENCY = "$€£₹¥"
FILLABLE = {"", "text", "number", "search", "email", "tel", "url"}


class RoleTarget(Contract):
    role: AriaRole
    name: Annotated[str, StringConstraints(min_length=1, max_length=120)]


class LabelTarget(Contract):
    label: Annotated[str, StringConstraints(min_length=1, max_length=120)]


class TextTarget(Contract):
    text: Annotated[str, StringConstraints(min_length=1, max_length=120)]


# A test ID string, or an accessible role and exact name, a form label, or exact visible text.
Target = Union[TestId, RoleTarget, LabelTarget, TextTarget]


def target_text(target) -> str:
    if isinstance(target, str):
        return target
    if isinstance(target, RoleTarget):
        return f"{target.role} “{target.name}”"
    if isinstance(target, LabelTarget):
        return f"field labelled “{target.label}”"
    return f"text “{target.text}”"


class Capture(Contract):
    action: Literal["capture"]
    target: Target
    save_as: Name
    kind: Kind = "number"


class Click(Contract):
    action: Literal["click"]
    target: Target


class Fill(Contract):
    action: Literal["fill"]
    target: Target
    value: str = Field(max_length=200)


class Navigate(Contract):
    action: Literal["navigate"]
    path: str = Field(pattern=r"^/(?:[^/?#\\][^?#\\]*)?$", max_length=250)


class Reload(Contract):
    action: Literal["reload"]


class Resize(Contract):
    action: Literal["resize"]
    width: int = Field(ge=320, le=1920)


class WaitFor(Contract):
    action: Literal["wait_for"]
    target: Target
    state: Literal["visible", "hidden"] = "visible"


Step = Annotated[Union[Capture, Click, Fill, Navigate, Reload, Resize, WaitFor],
                 Field(discriminator="action")]


class Var(Contract):
    var: Name


class Value(Contract):
    value: str = Field(max_length=200)


class Add(Contract):
    add: list["Expr"] = Field(min_length=2, max_length=2)


class Subtract(Contract):
    subtract: list["Expr"] = Field(min_length=2, max_length=2)


class Multiply(Contract):
    multiply: list["Expr"] = Field(min_length=2, max_length=2)


Expr = Union[Var, Value, Add, Subtract, Multiply]
for _model in (Add, Subtract, Multiply):
    _model.model_rebuild()

Operator = Literal["equals", "not_equals", "greater_than", "greater_or_equal",
                   "less_than", "less_or_equal", "contains", "not_contains"]
ORDERED = {"greater_than", "greater_or_equal", "less_than", "less_or_equal"}
TEXTUAL = {"contains", "not_contains"}


class Assertion(Contract):
    operator: Operator
    actual: Expr
    expected: Expr
    tolerance: str | None = Field(default=None, pattern=r"^[0-9]{1,6}(?:\.[0-9]{1,6})?$")


class OracleSpec(Contract):
    """An approved, versioned oracle. ``source`` records why the rule is authoritative."""
    version: Literal[1]
    id: Annotated[str, StringConstraints(pattern=r"^[a-z0-9][a-z0-9-]{0,47}$")]
    title: Label
    requirement: Label
    source: Literal["approved_business_rule", "specification", "regression_test", "technical_invariant",
                    "user_goal"]
    severity: Literal["High", "Medium", "Low"] = "Medium"
    steps: list[Step] = Field(min_length=1, max_length=20)
    assertions: list[Assertion] = Field(min_length=1, max_length=10)

    @model_validator(mode="after")
    def well_typed(self):
        kinds: dict[str, str] = {}
        for step in self.steps:
            if isinstance(step, Capture):
                if step.save_as in kinds:
                    raise ValueError(f"Variable {step.save_as} is captured twice")
                kinds[step.save_as] = "text" if step.kind == "presence" else step.kind
        for assertion in self.assertions:
            left, right = expr_kind(assertion.actual, kinds), expr_kind(assertion.expected, kinds)
            if assertion.operator in TEXTUAL:
                if left != "text":
                    raise ValueError("Text operators need a captured text value")
            elif assertion.operator in ORDERED and "number" not in (left, right):
                raise ValueError("Ordering operators need a numeric operand")
            elif left == "text" and right == "text" and assertion.tolerance:
                raise ValueError("Tolerance applies only to numeric comparisons")
        return self

    @property
    def mutates(self) -> bool:
        return any(isinstance(s, (Click, Fill)) for s in self.steps)

    @property
    def paths(self) -> set[str]:
        return {s.path for s in self.steps if isinstance(s, Navigate)}


def expr_kind(expr, kinds: dict[str, str], depth: int = 0) -> str:
    """Static type of an expression; literals adapt to the other operand ("any")."""
    if depth > MAX_DEPTH:
        raise ValueError("Expression nesting is too deep")
    if isinstance(expr, Var):
        if expr.var not in kinds:
            raise ValueError(f"Variable {expr.var} is used before it is captured")
        return kinds[expr.var]
    if isinstance(expr, Value):
        return "any"
    for operand in operands(expr):
        if expr_kind(operand, kinds, depth + 1) == "text":
            raise ValueError("Arithmetic needs numeric operands")
    return "number"


def operands(expr):
    return getattr(expr, "add", None) or getattr(expr, "subtract", None) or expr.multiply


class Blocked(Exception):
    """The oracle's prerequisites were not met; no verdict is possible."""


def parse_number(text: str) -> Decimal:
    cleaned = text.strip()
    if cleaned[:1] in CURRENCY:
        cleaned = cleaned[1:].strip()
    if not NUMBER.fullmatch(cleaned):
        raise Blocked(f"“{text[:40]}” is not a plain decimal value")
    return Decimal(cleaned.replace(",", ""))


def describe(step) -> str:
    match step:
        case Capture():
            if step.kind == "presence":
                return f"Check whether {target_text(step.target)} is visible, as {step.save_as}."
            return f"Read {step.kind} {target_text(step.target)} as {step.save_as}."
        case Click():
            return f"Click {target_text(step.target)}."
        case Fill():
            return f"Enter “{step.value}” into {target_text(step.target)}."
        case Navigate():
            return f"Open {step.path}."
        case Reload():
            return "Reload the page."
        case Resize():
            return f"Resize the viewport to {step.width}px."
        case WaitFor():
            return f"Wait until {target_text(step.target)} is {step.state}."


def describe_expr(expr) -> str:
    if isinstance(expr, Var):
        return expr.var
    if isinstance(expr, Value):
        return repr(expr.value)
    symbol = {"add": "+", "subtract": "−", "multiply": "×"}[next(iter(expr.model_fields_set))]
    left, right = operands(expr)
    return f"({describe_expr(left)} {symbol} {describe_expr(right)})"


def describe_assertion(a: Assertion) -> str:
    text = f"Assert {describe_expr(a.actual)} {a.operator.replace('_', ' ')} {describe_expr(a.expected)}"
    return text + (f" within {a.tolerance}." if a.tolerance else ".")


def locate(page: Page, target) -> Locator:
    if isinstance(target, str):
        return page.get_by_test_id(target)
    if isinstance(target, RoleTarget):
        return page.get_by_role(target.role, name=target.name, exact=True)
    if isinstance(target, LabelTarget):
        return page.get_by_label(target.label, exact=True)
    return page.get_by_text(target.text, exact=True)


async def unique(page: Page, target) -> Locator:
    found = locate(page, target)
    if await found.count() != 1 or not await found.is_visible():
        raise Blocked(f"{target_text(target)} was missing, duplicated or hidden")
    return found


CLICK_KIND = """e => {
  const role = e.getAttribute('role');
  if (e.tagName === 'BUTTON' && e.type === 'button' && !e.form) return 'button';
  if (e.tagName === 'A' && e.href) return 'link:' + e.href;
  if (e.form || (e.tagName === 'BUTTON' && e.type === 'submit') || (e.tagName === 'INPUT' && ['submit', 'image'].includes(e.type))) return 'submit';
  return 'control';
}"""


async def read(page: Page, test_id) -> str:
    target = await unique(page, test_id)
    if await target.evaluate("e => e instanceof HTMLInputElement || e instanceof HTMLTextAreaElement"):
        return await target.input_value()
    return (await target.inner_text()).strip()


async def perform(page: Page, step, origin: str, variables: dict, allow_submit: bool = False):
    match step:
        case Capture() if step.kind == "presence":
            found = locate(page, step.target)
            try:
                await expect(found.first).to_be_visible(timeout=2000)
            except AssertionError:
                variables[step.save_as] = "missing"
                return
            if await found.count() > 1:
                raise Blocked(f"{target_text(step.target)} matched more than one element")
            variables[step.save_as] = "visible"
        case Capture():
            text = await read(page, step.target)
            variables[step.save_as] = parse_number(text) if step.kind == "number" else text
        case Click():
            target = await unique(page, step.target)
            kind = await target.evaluate(CLICK_KIND)
            # Submitting forms needs the "submit test data" grant; links must stay on the approved origin.
            if kind.startswith("link:"):
                from .contracts import local_origin
                try:
                    same = local_origin(kind[5:]) == origin
                except ValueError:
                    same = False
                if not same:
                    raise Blocked(f"{target_text(step.target)} leaves the approved origin")
            elif kind == "submit" and not allow_submit:
                raise Blocked(f"{target_text(step.target)} submits a form, which this inspection does not allow")
            if not await target.is_enabled():
                raise Blocked(f"{target_text(step.target)} is disabled")
            await target.click()
            if kind.startswith("link:") or kind == "submit":
                try:
                    await page.wait_for_load_state("load", timeout=5000)
                except Exception:  # noqa: BLE001 — client-side navigation may not load a document
                    pass
        case Fill():
            target = await unique(page, step.target)
            if not await target.is_editable() or not await target.evaluate(
                    "(e, ok) => e instanceof HTMLTextAreaElement || (e instanceof HTMLInputElement && ok.includes(e.getAttribute('type') ?? ''))",
                    sorted(FILLABLE)):
                raise Blocked(f"{target_text(step.target)} is not an editable plain text field")
            await target.fill(step.value)
        case Navigate():
            response = await page.goto(origin + step.path, wait_until="load", timeout=7000)
            if response is None or not response.ok:
                raise Blocked(f"{step.path} did not load")
        case Reload():
            response = await page.reload(wait_until="load", timeout=7000)
            if response is None or not response.ok:
                raise Blocked("The reloaded document did not load")
        case Resize():
            await page.set_viewport_size({"width": step.width, "height": 812})
        case WaitFor():
            try:
                await expect(locate(page, step.target)).to_be_visible(
                    visible=step.state == "visible", timeout=2000)
            except AssertionError as error:
                raise Blocked(f"{target_text(step.target)} did not become {step.state}") from error


def evaluate(expr, variables: dict):
    if isinstance(expr, Var):
        return variables[expr.var]
    if isinstance(expr, Value):
        return expr.value
    left, right = (to_number(evaluate(e, variables)) for e in operands(expr))
    with localcontext() as ctx:
        ctx.prec = 42
        if isinstance(expr, Add):
            return left + right
        if isinstance(expr, Subtract):
            return left - right
        return left * right


def to_number(value) -> Decimal:
    if isinstance(value, Decimal):
        return value
    try:
        return parse_number(value)
    except (Blocked, InvalidOperation) as error:
        raise Blocked(f"“{value}” is not numeric") from error


def holds(a: Assertion, actual, expected) -> bool:
    if a.operator in TEXTUAL:
        found = str(expected) in str(actual)
        return found if a.operator == "contains" else not found
    if isinstance(actual, Decimal) or isinstance(expected, Decimal):
        actual, expected = to_number(actual), to_number(expected)
        if a.operator in ("equals", "not_equals"):
            same = abs(actual - expected) <= Decimal(a.tolerance or "0")
            return same if a.operator == "equals" else not same
    elif a.operator in ORDERED:
        raise Blocked("Ordering requires numbers")
    return {
        "equals": lambda: actual == expected, "not_equals": lambda: actual != expected,
        "greater_than": lambda: actual > expected, "greater_or_equal": lambda: actual >= expected,
        "less_than": lambda: actual < expected, "less_or_equal": lambda: actual <= expected,
    }[a.operator]()


async def run_oracle(page: Page, spec: OracleSpec, origin: str, allow_submit: bool = False):
    """Return (passed, actual, signature). Raises Blocked when no verdict is possible."""
    variables: dict = {}
    for step in spec.steps:
        await perform(page, step, origin, variables, allow_submit)
    failures, notes = [], []
    for index, assertion in enumerate(spec.assertions):
        actual, expected = evaluate(assertion.actual, variables), evaluate(assertion.expected, variables)
        ok = holds(assertion, actual, expected)
        notes.append(f"{describe_expr(assertion.actual)} = {actual}; expected {assertion.operator.replace('_', ' ')} {expected}"
                     + ("" if ok else " (violated)"))
        if not ok:
            failures.append(f"{index}:{actual}:{expected}")
    signature = f"dsl-v1:{spec.id}:" + "|".join(failures) if failures else None
    return not failures, "; ".join(notes) + ".", signature
