import argparse
import asyncio
import json
import os
import secrets
import socket
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import urlsplit

import uvicorn

from .contracts import Suite, local_origin
from .fixture import fixture_app
from .foreman import prioritize
from .ledger import Ledger
from .plan import make_plan
from .service import local_service
from .supervisor import run


@contextmanager
def runner_directory(root: Path):
    """Prevent a second runner from recovering another live supervisor's jobs."""
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    with (root / "runner.lock").open("a+b") as lock:
        try:
            if os.name == "nt":
                import msvcrt

                lock.seek(0)
                msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl

                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            raise SystemExit(
                "This data directory already has an active runner."
            ) from None
        yield


def main():
    parser = argparse.ArgumentParser(prog="python -m pitstop")
    cmds = parser.add_subparsers(dest="command", required=True)
    fixture = cmds.add_parser("fixture")
    fixture.add_argument("--port", type=int, default=8766)
    cmds.add_parser("crew-check", help="Test the configured model key with one tool-calling request")
    for command in ("inspect", "serve"):
        sub = cmds.add_parser(command)
        source = sub.add_mutually_exclusive_group(required=True)
        source.add_argument(
            "--suite",
            type=Path,
            help="JSON file with explicit interaction and journey expectations",
        )
        source.add_argument(
            "--url",
            help="Local entry URL for document, viewport and accessibility checks",
        )
        sub.add_argument("--goal", help="Optional inspection objective")
        sub.add_argument(
            "--authorize-origin",
            required=True,
            help="Exact HTTP loopback origin approved for inspection",
        )
        sub.add_argument("--data", type=Path, default=Path(".pitstop"))
        sub.add_argument(
            "--ai",
            action="store_true",
            help="Send aggregate control counts and check IDs to the configured hosted model",
        )
        sub.add_argument("--project", type=Path, help="Grant read-only access to this project folder")
        sub.add_argument("--crew", action="store_true",
                         help="Enable the AI crew using PITSTOP_PROVIDER, PITSTOP_MODEL and PITSTOP_API_KEY")
        sub.add_argument("--full", action="store_true", help="Run the full vibe-coder check-up catalogue")
        if command == "serve":
            sub.add_argument("--port", type=int, default=8765)
            sub.add_argument("--desktop-parent", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.command == "fixture":
        uvicorn.run(fixture_app(), host="127.0.0.1", port=args.port, access_log=False)
        return
    if args.command == "crew-check":
        from .agents.providers import CrewConfig, ProviderError, check_connection
        try:
            config = CrewConfig.from_env()
            if config is None:
                raise ValueError("Set PITSTOP_PROVIDER and PITSTOP_MODEL")
            print(json.dumps(asyncio.run(check_connection(config))), flush=True)
        except (ValueError, ProviderError) as error:
            print(json.dumps({"ok": False, "error": str(error)}), flush=True)
            raise SystemExit(1) from None
        return
    if args.suite:
        data = json.loads(args.suite.read_bytes())
    else:
        data = {
            "name": "Local website inspection",
            "url": args.url,
            "goal": "Check document loading, responsive layout and image descriptions.",
        }
    if args.goal:
        data["goal"] = args.goal
    if args.full:
        data["catalogue"] = "full"
    project = None
    if args.project:
        project = args.project.resolve()
        if not project.is_dir():
            parser.error("--project must be an existing folder")
        data.setdefault("use_project", True)
    crew = None
    if args.crew:
        from .agents.providers import CrewConfig
        try:
            crew = CrewConfig.from_env()
        except ValueError as error:
            parser.error(str(error))
        if crew is None:
            parser.error("--crew requires PITSTOP_PROVIDER and PITSTOP_MODEL (and a key for hosted providers)")
        data.setdefault("agents", True)
        data["catalogue"] = "full"
    suite = Suite.model_validate(data)
    if local_origin(suite.url) != local_origin(args.authorize_origin):
        parser.error("The suite URL must match the approved origin")
    if args.ai and not all(os.getenv(k) for k in ("OPENAI_API_KEY", "PITSTOP_MODEL")):
        parser.error("--ai requires OPENAI_API_KEY and PITSTOP_MODEL")
    if args.command == "serve" and (urlsplit(suite.url).port or 80) == args.port:
        parser.error("Choose a control port different from the target port")
    with runner_directory(args.data):
        ledger = Ledger(args.data)
        if args.command == "inspect":
            ledger.recover()
            key = ledger.create(suite, make_plan(suite))
            try:
                asyncio.run(run(ledger, key, suite, prioritize if args.ai else None, crew=crew, project=project))
            finally:
                print(json.dumps(ledger.report(key), indent=2, ensure_ascii=True))
        else:
            token = os.environ.get("PITSTOP_TOKEN") or secrets.token_urlsafe(32)
            if len(token) < 24:
                parser.error("Use a runner token of at least 24 characters")
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as listener:
                listener.bind(("127.0.0.1", args.port))
                port = listener.getsockname()[1]
                if port == (urlsplit(suite.url).port or 80):
                    parser.error("Control port overlaps the authorized target")
                print(f"Garage: http://127.0.0.1:{port}/local", flush=True)
                if not os.environ.get("PITSTOP_TOKEN"):
                    print(f"Local pairing token: {token}", flush=True)
                app = local_service(ledger, suite, token, hosted_ai=args.ai, crew=crew, project=project)
                server = uvicorn.Server(uvicorn.Config(app, access_log=False))
                if args.desktop_parent:
                    import sys
                    import threading
                    def watch_parent():
                        sys.stdin.buffer.read(1)
                        server.should_exit = True
                    threading.Thread(target=watch_parent, daemon=True).start()
                server.run(sockets=[listener])


if __name__ == "__main__":
    main()
