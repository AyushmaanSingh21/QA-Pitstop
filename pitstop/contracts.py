"""Operator-defined scope and typed results shared by the runner and local API."""

from __future__ import annotations

from typing import Annotated, Literal
from urllib.parse import urlsplit

from .dsl import OracleSpec

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

Role = Literal["wrench", "polish", "scout", "locksmith"]
EventKind = Literal[
    "job.started",
    "job.completed",
    "job.failed",
    "job.cancelled",
    "agent.assigned",
    "agent.working",
    "agent.completed",
    "plan.created",
    "browser.action",
    "check.completed",
    "finding.created",
    "tool.called",
    "agent.note",
    "question.asked",
    "report.summary",
]
Label = Annotated[
    str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)
]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


def local_origin(url: str) -> str:
    if any(ch.isspace() or ord(ch) < 32 for ch in url) or "\\" in url:
        raise ValueError("Invalid local URL")
    parts = urlsplit(url)
    if (
        parts.scheme != "http"
        or parts.hostname not in {"localhost", "127.0.0.1", "::1"}
        or parts.username is not None
        or parts.password is not None
        or parts.port == 0
    ):
        raise ValueError("Use an HTTP loopback URL without credentials")
    host = "[::1]" if parts.hostname == "::1" else parts.hostname
    return f"http://{host}:{parts.port or 80}"


class Interaction(Contract):
    button: Label
    heading: Label


class Journey(Contract):
    persona: Label
    link: Label
    heading: Label
    path: str = Field(pattern=r"^/[^?#\\]*$", max_length=250)

    @field_validator("path")
    @classmethod
    def relative(cls, value: str) -> str:
        if value.startswith("//"):
            raise ValueError("Journey destination must be a local path")
        return value


class ProductOracle(Contract):
    """Read-only product invariant. Operands are visible decimal text at stable test IDs."""
    version: Literal[1]
    requirement: Label
    unit_price: Label
    quantity: Label
    subtotal: Label

    @model_validator(mode="after")
    def distinct_operands(self):
        if len({self.unit_price, self.quantity, self.subtotal}) != 3:
            raise ValueError("Oracle operands require distinct identities")
        return self


class Suite(Contract):
    name: Label
    url: str = Field(max_length=500)
    goal: Label
    mechanics: list[Role] = Field(default_factory=lambda: ["wrench", "polish", "scout", "locksmith"], min_length=1,
                                  max_length=4)
    action: Interaction | None = None
    journeys: list[Journey] = Field(default_factory=list, max_length=2)
    screenshots: bool = False
    replay_state: Literal["unknown", "stateless_fixture"] = "unknown"
    product_oracle: ProductOracle | None = None
    oracles: list[OracleSpec] = Field(default_factory=list, max_length=8)
    # Oracles the AI crew proposed during a run, kept so exports replay exactly what was verified.
    proposed: list[OracleSpec] = Field(default_factory=list, max_length=24)
    revision: Label | None = None
    # "full" adds the security, reliability, accessibility and performance catalogue.
    catalogue: Literal["basic", "full"] = "basic"
    # 0 observe, 1 interact, 2 submit test data, 3 active security probes.
    tier: int = Field(1, ge=0, le=3)
    # Read the project folder granted when the runner started (never a path from the API).
    use_project: bool = False
    # Let the configured AI crew plan and explore. Findings still come only from the engine.
    agents: bool = False
    protected_paths: list[Annotated[str, StringConstraints(pattern=r"^/[^?#\\]*$", max_length=250)]] = Field(
        default_factory=list, max_length=10)

    @field_validator("protected_paths")
    @classmethod
    def local_paths(cls, paths: list[str]) -> list[str]:
        if any(p.startswith("//") for p in paths):
            raise ValueError("Protected pages must be local paths")
        return paths

    @model_validator(mode="after")
    def validate_roster(self):
        if len(set(self.mechanics)) != len(self.mechanics):
            raise ValueError("Choose each mechanic once")
        if self.journeys and "scout" not in self.mechanics:
            raise ValueError("Navigation journeys require Scout")
        if (self.action or self.oracles or self.product_oracle) and "wrench" not in self.mechanics:
            raise ValueError("Functional assertions require Wrench")
        if self.mechanics == ["scout"] and not self.journeys:
            raise ValueError("Scout needs a declared journey")
        if self.mechanics == ["locksmith"] and self.catalogue != "full":
            raise ValueError("Locksmith's security checks need the full check-up")
        return self

    @field_validator("oracles")
    @classmethod
    def distinct_oracles(cls, oracles: list[OracleSpec]) -> list[OracleSpec]:
        if len({o.id for o in oracles}) != len(oracles):
            raise ValueError("Oracle identifiers must be unique")
        return oracles

    @field_validator("url")
    @classmethod
    def target(cls, url: str) -> str:
        local_origin(url)
        if "?" in url or "#" in url:
            raise ValueError(
                "The entry URL must be free of query strings and fragments"
            )
        return url


class Check(Contract):
    id: str
    owner: Role
    title: str
    path: str
    expected: str
    steps: list[str]
    mandatory: bool = True
    severity: Literal["High", "Medium", "Low"] = "Medium"
    # Changes application state, so replay needs a declared equivalent start state.
    stateful: bool = False
    category: str | None = None
    # browser: Chromium against the app; project: read-only scan of the granted folder.
    surface: Literal["browser", "project"] = "browser"
    # The Crew Chief or a specialist proposed this check (engine-verified like any other).
    proposed_by: str | None = None


class Observation(Contract):
    status: Literal["passed", "failed", "blocked", "inconclusive", "not_applicable"]
    actual: str
    # Evidence lines such as file:line, missing headers or affected pages. Secrets are redacted.
    details: list[str] = Field(default_factory=list)
    severity: Literal["High", "Medium", "Low"] | None = None
    # Only the deterministic mismatch identity participates in replay matching.
    signature: str | None = None
    requests: int = 0
    console_errors: int = 0
    network_errors: int = 0
    duration_ms: int = 0
    screenshot: str | None = None

    @model_validator(mode="after")
    def require_signature(self):
        if self.status == "failed" and not self.signature:
            raise ValueError("A failed assertion needs a reproducible mismatch")
        return self
