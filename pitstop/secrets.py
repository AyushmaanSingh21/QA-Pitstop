"""Known secret formats, detection and redaction.

Only formats that are server-only by design are reported. Browser-safe keys
(Firebase web config, Supabase anon keys, Stripe publishable keys) are
deliberately ignored, so a finding here is a real leak rather than noise.
Values never leave this module unredacted.
"""
from __future__ import annotations

import base64
import hashlib
import json
import re
from dataclasses import dataclass

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("Anthropic API key", re.compile(r"sk-ant-[A-Za-z0-9_-]{20,}")),
    ("OpenAI API key", re.compile(r"sk-(?:proj-|svcacct-|admin-)?[A-Za-z0-9_-]{32,}")),
    ("Stripe secret key", re.compile(r"(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("AWS access key", re.compile(r"(?:AKIA|ASIA)[0-9A-Z]{16}")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{36,}|github_pat_[A-Za-z0-9_]{40,}")),
    ("Slack token", re.compile(r"xox[baprs]-[A-Za-z0-9-]{20,}")),
    ("SendGrid key", re.compile(r"SG\.[A-Za-z0-9_-]{22}\.[A-Za-z0-9_-]{43}")),
    ("Groq API key", re.compile(r"gsk_[A-Za-z0-9]{40,}")),
    ("Private key", re.compile(r"-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----")),
]
JWT = re.compile(r"eyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")


@dataclass(frozen=True)
class Secret:
    kind: str
    value: str

    @property
    def redacted(self) -> str:
        digest = hashlib.sha256(self.value.encode()).hexdigest()[:8]
        return f"[REDACTED {self.kind} {self.value[:4]}… #{digest}]"


def _jwt_role(token: str) -> str | None:
    try:
        payload = token.split(".")[1]
        data = json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except (ValueError, IndexError, UnicodeDecodeError):
        return None
    return data.get("role") if isinstance(data, dict) else None


def find(text: str) -> list[Secret]:
    found: dict[str, Secret] = {}
    for kind, pattern in PATTERNS:
        for match in pattern.finditer(text):
            value = match.group(0)
            if kind == "OpenAI API key" and value.startswith("sk-ant-"):
                continue
            found.setdefault(value, Secret(kind, value))
    for match in JWT.finditer(text):
        if _jwt_role(match.group(0)) == "service_role":
            found.setdefault(match.group(0), Secret("Supabase service-role key", match.group(0)))
    return list(found.values())


def redact(text: str) -> str:
    for secret in sorted(find(text), key=lambda s: -len(s.value)):
        text = text.replace(secret.value, secret.redacted)
    return text


def lines_with_secrets(text: str) -> list[tuple[int, Secret]]:
    hits = []
    for number, line in enumerate(text.splitlines(), 1):
        for secret in find(line):
            hits.append((number, secret))
    return hits
