import json
import socket
import threading
import time
from contextlib import contextmanager
from pathlib import Path

import pytest
import uvicorn

from pitstop.contracts import Suite
from pitstop.fixture import fixture_app


@contextmanager
def serve(app):
    sock = socket.socket()
    sock.bind(("127.0.0.1", 0))
    origin = f"http://127.0.0.1:{sock.getsockname()[1]}"
    server = uvicorn.Server(
        uvicorn.Config(app, log_level="error", ws="websockets-sansio")
    )
    thread = threading.Thread(
        target=server.run, kwargs={"sockets": [sock]}, daemon=True
    )
    thread.start()
    try:
        for _ in range(200):
            if server.started:
                break
            time.sleep(0.025)
        assert server.started
        yield origin
    finally:
        server.should_exit = True
        thread.join(5)
        sock.close()


@pytest.fixture(scope="session")
def fixture_origin():
    with serve(fixture_app()) as origin:
        yield origin


@pytest.fixture
def suite(fixture_origin):
    spec = json.loads(Path("fixtures/storefront.json").read_text(encoding="utf8"))
    return Suite.model_validate({**spec, "url": fixture_origin + "/broken/"})
