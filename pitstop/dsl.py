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
Kind = Literal["number", "text"]
MAX_DEPTH = 4
NUMBER = re.compile(r"^-?(?:[0-9]{1,14}|[0-9]{1,3}(?:,[0-9]{3}){1,4})(?:\.[0-9]{1,6})?$")
CURRENCY = "$€£₹¥"
FILLABLE = {"", "text", "number", "search", "email", "tel", "url"}


class Capture(Contract):
    action: Literal["capture"]
    target: TestId
    save_as: Name
    kind: Kind = "number"


class Click(Contract):
    action: Literal["click"]
    target: TestId


class Fill(Contract):
    action: Literal["fill"]
    target: TestId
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
    target: TestId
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
    source: Literal["approved_business_rule", "specification", "regression_test", "technical_invariant"]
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
                kinds[step.save_as] = step.kind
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
            return f"Read {step.kind} {step.target} as {step.save_as}."
        case Click():
            return f"Click {step.target}."
        case Fill():
            return f"Enter “{step.value}” into {step.target}."
        case Navigate():
            return f"Open {step.path}."
        case Reload():
            return "Reload the page."
        case Resize():
            return f"Resize the viewport to {step.width}px."
        case WaitFor():
            return f"Wait until {step.target} is {step.state}."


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


async def unique(page: Page, test_id: str) -> Locator:
    target = page.get_by_test_id(test_id)
    if await target.count() != 1 or not await target.is_visible():
        raise Blocked(f"{test_id} was missing, duplicated or hidden")
    return target


async def read(page: Page, test_id: str) -> str:
    target = await unique(page, test_id)
    if await target.evaluate("e => e instanceof HTMLInputElement || e instanceof HTMLTextAreaElement"):
        return await target.input_value()
    return (await target.inner_text()).strip()


async def perform(page: Page, step, origin: str, variables: dict):
    match step:
        case Capture():
            text = await read(page, step.target)
            variables[step.save_as] = parse_number(text) if step.kind == "number" else text
        case Click():
            target = await unique(page, step.target)
            # Same safety contract as declared actions: never submit forms or follow links.
            if not await target.is_enabled() or not await target.evaluate(
                    "e => e.tagName === 'BUTTON' && e.type === 'button' && !e.form"):
                raise Blocked(f"{step.target} is not an enabled non-submitting button")
            await target.click()
        case Fill():
            target = await unique(page, step.target)
            if not await target.is_editable() or not await target.evaluate(
                    "(e, ok) => e instanceof HTMLTextAreaElement || (e instanceof HTMLInputElement && ok.includes(e.getAttribute('type') ?? ''))",
                    sorted(FILLABLE)):
                raise Blocked(f"{step.target} is not an editable plain text field")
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
                await expect(page.get_by_test_id(step.target)).to_be_visible(
                    visible=step.state == "visible", timeout=2000)
            except AssertionError as error:
                raise Blocked(f"{step.target} did not become {step.state}") from error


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


async def run_oracle(page: Page, spec: OracleSpec, origin: str):
    """Return (passed, actual, signature). Raises Blocked when no verdict is possible."""
    variables: dict = {}
    for step in spec.steps:
        await perform(page, step, origin, variables)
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
