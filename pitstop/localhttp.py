"""Plain HTTP requests to the approved loopback origin only.

Used for header, CORS, exposed-file and probe checks where a browser would
hide the raw response. Redirects are never followed.
"""
from __future__ import annotations

import asyncio
import http.client
from dataclasses import dataclass
from urllib.parse import urlsplit

from .contracts import local_origin

MAX_BODY = 2_000_000


@dataclass
class Response:
    status: int
    headers: list[tuple[str, str]]
    body: bytes
    elapsed: float

    def header(self, name: str) -> str | None:
        name = name.lower()
        return next((v for k, v in self.headers if k == name), None)

    def all(self, name: str) -> list[str]:
        name = name.lower()
        return [v for k, v in self.headers if k == name]

    @property
    def text(self) -> str:
        return self.body.decode("utf-8", errors="replace")

    @property
    def content_type(self) -> str:
        return (self.header("content-type") or "").lower()


def _send(origin: str, target: str, method: str, headers: dict, body: bytes | None, timeout: float) -> Response:
    import time

    url = target if target.startswith("http") else origin + target
    if local_origin(url) != origin:
        raise ValueError("Request outside the approved origin")
    parts = urlsplit(url)
    connection = http.client.HTTPConnection("127.0.0.1", parts.port or 80, timeout=timeout)
    path = (parts.path or "/") + (f"?{parts.query}" if parts.query else "")
    start = time.monotonic()
    try:
        connection.request(method, path, body=body, headers={"Host": parts.netloc, "User-Agent": "PitStopQA", **headers})
        response = connection.getresponse()
        data = response.read(MAX_BODY)
        return Response(response.status, [(k.lower(), v) for k, v in response.getheaders()], data,
                        time.monotonic() - start)
    finally:
        connection.close()


async def request(origin: str, target: str, method: str = "GET", headers: dict | None = None,
                  body: bytes | None = None, timeout: float = 6) -> Response:
    return await asyncio.to_thread(_send, origin, target, method, headers or {}, body, timeout)
