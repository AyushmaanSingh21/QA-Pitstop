import os
import secrets
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import Request, urlopen


def test_ephemeral_runner_port_serves_authenticated_config(tmp_path):
    token = secrets.token_urlsafe()
    process = subprocess.Popen(
        [sys.executable, "-m", "pitstop", "serve", "--suite", "fixtures/storefront.json",
         "--authorize-origin", "http://127.0.0.1:8766", "--data", str(tmp_path), "--port", "0"],
        env={**os.environ, "PITSTOP_TOKEN": token}, stdout=subprocess.PIPE, text=True,
    )
    try:
        address = process.stdout.readline().strip().removeprefix("Garage: ")
        assert address.startswith("http://127.0.0.1:")
        request = Request(address.removesuffix("/local") + "/api/config",
                          headers={"Authorization": "Bearer " + token})
        deadline = time.monotonic() + 10
        while True:
            try:
                with urlopen(request, timeout=1) as response:
                    assert response.status == 200
                break
            except URLError:
                if time.monotonic() >= deadline:
                    raise
                time.sleep(.05)
    finally:
        process.terminate()
        process.wait(timeout=10)
