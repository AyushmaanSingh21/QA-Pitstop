"""Read-only static checks over the project folder the owner granted.

Nothing here executes project code or writes to the folder. Git is only asked to
list files and print history. Secret values are redacted before they leave this
module.
"""
from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from .contracts import Observation
from .secrets import find, redact

SKIP_DIRS = {"node_modules", ".git", "dist", "build", ".next", ".nuxt", ".svelte-kit", ".output", ".vercel",
             ".venv", "venv", "env", "__pycache__", ".pytest_cache", "coverage", ".turbo", ".cache", "out",
             "target", ".idea", ".vscode", ".pitstop", "vendor"}
TEXT = {".js", ".jsx", ".ts", ".tsx", ".mjs", ".cjs", ".vue", ".svelte", ".astro", ".py", ".rb", ".go", ".php",
        ".java", ".kt", ".cs", ".rs", ".json", ".yaml", ".yml", ".toml", ".sql", ".rules", ".html", ".md",
        ".txt", ".ini", ".cfg", ".env", ".sh", ".tf", ".prisma"}
ENV_FILE = re.compile(r"^\.env(\..+)?$")
ENV_TEMPLATE = re.compile(r"\.(example|sample|template|dist|defaults)$")
PUBLIC_SECRET = re.compile(r"\b((?:NEXT_PUBLIC|VITE|EXPO_PUBLIC|REACT_APP|PUBLIC|NUXT_PUBLIC)_[A-Z0-9_]*"
                           r"(?:SECRET|SERVICE_ROLE|PRIVATE|PASSWORD|OPENAI|ANTHROPIC|GEMINI|GROQ|DATABASE_URL|"
                           r"STRIPE_SECRET|STRIPE_SK|ADMIN_KEY|WEBHOOK_SECRET)[A-Z0-9_]*)\b")
SINKS = re.compile(r"dangerouslySetInnerHTML|v-html=|\{@html\s|\.innerHTML\s*=(?!\s*['\"`]{2})|"
                   r"insertAdjacentHTML\(|\|\s*safe\b|mark_safe\(")
SANITIZER = re.compile(r"DOMPurify|sanitize-html|isomorphic-dompurify|bleach\.clean|sanitize\(", re.I)
SQL_BUILD = re.compile(r"(?:execute|executemany|query|raw|run|all|get)\(\s*f[\"'][^\"']*(?:SELECT|INSERT|UPDATE|DELETE)"
                       r"[^\"']*\{|\$queryRawUnsafe\(|\$executeRawUnsafe\(|"
                       r"(?:query|execute|raw|run|all|get)\(\s*`[^`]*(?:SELECT|INSERT|UPDATE|DELETE)[^`]*\$\{|"
                       r"[\"'](?:SELECT|INSERT INTO|UPDATE|DELETE FROM)\b[^\"']*[\"']\s*\+\s*\w", re.I)
DEBUG = [
    (re.compile(r"app\.run\([^)]*debug\s*=\s*True"), "Flask debug server enabled", "High"),
    (re.compile(r"^\s*DEBUG\s*=\s*True\b", re.M), "DEBUG = True in settings", "Medium"),
    (re.compile(r"productionBrowserSourceMaps\s*:\s*true"), "Next.js production source maps enabled", "Low"),
    (re.compile(r"build\s*:\s*\{[^}]*sourcemap\s*:\s*true", re.S), "Vite production source maps enabled", "Low"),
]
WEBHOOK_VERIFY = re.compile(r"constructEvent|construct_event|verifyHeader|verify_header|Webhook\.verify|"
                            r"svix|validateWebhook|verifySignature|timingSafeEqual|compare_digest|hmac", re.I)
MONITORING = re.compile(r"@sentry/|sentry[-_]sdk|logrocket|@bugsnag|rollbar|@highlight-run|posthog|dd-trace|"
                        r"@datadog|newrelic|@axiomhq|@logtail|honeybadger", re.I)
LIMITER = re.compile(r"express-rate-limit|rate-limiter-flexible|@upstash/ratelimit|slowapi|flask-limiter|"
                     r"django-ratelimit|@nestjs/throttler|hono-rate-limiter|express-slow-down|limits\b", re.I)
SEVERITY = {"High": 3, "Medium": 2, "Low": 1}


def obs(ok: bool, actual: str, details: list[str], signature: str, severity=None) -> Observation:
    return Observation(status="passed" if ok else "failed", actual=actual, details=details[:20],
                       signature=None if ok else signature, severity=None if ok else severity)


class Project:
    def __init__(self, root: Path):
        self.root = root.resolve()
        self.git = (self.root / ".git").exists()
        self.files: dict[str, str] = {}
        self.env_files: list[str] = []
        listed = self._git("ls-files", "-co", "--exclude-standard") if self.git else None
        paths = ([self.root / p for p in listed.splitlines() if p] if listed is not None
                 else [p for p in self.root.rglob("*") if p.is_file()])
        for path in paths[:5000]:
            rel = path.relative_to(self.root).as_posix()
            if any(part in SKIP_DIRS for part in rel.split("/")[:-1]):
                continue
            if ENV_FILE.match(path.name):
                self.env_files.append(rel)
            if path.suffix.lower() not in TEXT and not ENV_FILE.match(path.name) and path.name not in (
                    "Dockerfile", "requirements.txt", ".gitignore"):
                continue
            try:
                if path.stat().st_size > 512_000:
                    continue
                self.files[rel] = path.read_text(encoding="utf-8", errors="ignore")
            except OSError:
                continue
        # Env files ignored by git are still worth checking for public prefixes.
        for path in self.root.glob(".env*"):
            if path.is_file() and path.name not in {Path(p).name for p in self.env_files}:
                self.env_files.append(path.name)
                try:
                    self.files[path.name] = path.read_text(encoding="utf-8", errors="ignore")
                except OSError:
                    pass
        self.dependencies = self._dependencies()

    def _git(self, *args: str) -> str | None:
        try:
            result = subprocess.run(["git", "-C", str(self.root), *args], capture_output=True, timeout=30,
                                    check=False, stdin=subprocess.DEVNULL)
        except (OSError, subprocess.TimeoutExpired):
            return None
        return result.stdout.decode("utf-8", errors="ignore") if result.returncode == 0 else None

    def _dependencies(self) -> str:
        names = []
        for rel, text in self.files.items():
            name = rel.rsplit("/", 1)[-1]
            if name == "package.json":
                try:
                    data = json.loads(text)
                except ValueError:
                    continue
                for key in ("dependencies", "devDependencies"):
                    names += list((data.get(key) or {}).keys())
            elif name.startswith("requirements") or name == "pyproject.toml" or name == "Pipfile":
                names.append(text)
        return "\n".join(names)

    def stack(self) -> list[str]:
        deps = self.dependencies.lower()
        known = ["next", "vite", "react", "vue", "svelte", "astro", "express", "fastapi", "flask", "django",
                 "supabase", "firebase", "stripe", "prisma", "drizzle", "mongoose", "openai", "anthropic"]
        return [k for k in known if re.search(rf"(^|[^a-z]){re.escape(k)}", deps)]

    def source(self):
        for rel, text in self.files.items():
            if not ENV_FILE.match(rel.rsplit("/", 1)[-1]) and not rel.endswith((".md", ".txt")):
                yield rel, text


def secrets_in_code(p: Project) -> Observation:
    hits = []
    for rel, text in p.files.items():
        if ENV_FILE.match(rel.rsplit("/", 1)[-1]):
            continue  # Covered by the environment-file check.
        for number, line in enumerate(text.splitlines(), 1):
            for secret in find(line):
                hits.append(f"{rel}:{number} {secret.kind} {secret.redacted}")
    return obs(not hits, f"{len(hits)} server-only key(s) written into source files." if hits
               else f"Scanned {len(p.files)} file(s); no server-only keys in source.", hits,
               "code-secrets:" + ",".join(sorted(h.split(" ")[0] for h in hits)))


def env_files(p: Project) -> Observation:
    real = [f for f in p.env_files if not ENV_TEMPLATE.search(f)]
    if not real:
        return Observation(status="not_applicable", actual="No .env files found in the project folder.")
    if not p.git:
        ignore = (p.root / ".gitignore").read_text(errors="ignore") if (p.root / ".gitignore").exists() else ""
        ok = re.search(r"^\.env", ignore, re.M) is not None
        return obs(ok, ".env files are listed in .gitignore." if ok else ".env files are not listed in .gitignore.",
                   [] if ok else [f"{f} is not ignored" for f in real], "code-env:unignored", "Medium")
    tracked = set((p._git("ls-files") or "").splitlines())
    committed = [f for f in real if f in tracked]
    unignored = [f for f in real if f not in tracked and p._git("check-ignore", "-q", f) is None]
    details = [f"{f} is committed to git" for f in committed] + [f"{f} is not ignored and will be committed by "
                                                                  f"`git add .`" for f in unignored]
    return obs(not details, f"{len(details)} environment file problem(s)." if details
               else f"{len(real)} .env file(s) are ignored by git.", details,
               "code-env:" + ",".join(committed + unignored), "High" if committed else "Medium")


def git_history(p: Project) -> Observation:
    if not p.git:
        return Observation(status="not_applicable", actual="The project folder is not a git repository.")
    log = p._git("log", "--all", "-p", "--no-color", "-n", "300", "--unified=0", "--format=commit %h") or ""
    hits, commit, current = [], "", ""
    for line in log[:30_000_000].splitlines():
        if line.startswith("commit "):
            commit = line[7:]
        elif line.startswith("+++ b/"):
            current = line[6:]
        elif line.startswith("+") and not line.startswith("+++"):
            for secret in find(line):
                hits.append(f"commit {commit} {current}: {secret.kind} {secret.redacted}")
    unique = list(dict.fromkeys(hits))
    return obs(not unique, f"{len(unique)} key(s) appear in git history. Revoke them even if they are gone now."
               if unique else "No server-only keys found in the last 300 commits.", unique,
               "code-history:" + ",".join(sorted({h.split(": ")[0] for h in unique})))


def public_env(p: Project) -> Observation:
    hits = []
    for rel, text in p.files.items():
        for number, line in enumerate(text.splitlines(), 1):
            for name in PUBLIC_SECRET.findall(line):
                hits.append(f"{rel}:{number} {name}")
    unique = list(dict.fromkeys(hits))
    return obs(not unique, f"{len(unique)} secret-looking variable(s) use a browser-exposed prefix." if unique
               else "No secret-looking variables use public prefixes.", unique,
               "code-public-env:" + ",".join(sorted({h.split(" ")[1] for h in unique})))


def debug(p: Project) -> Observation:
    hits, worst = [], None
    for rel, text in p.source():
        for pattern, label, severity in DEBUG:
            if match := pattern.search(text):
                line = text[:match.start()].count("\n") + 1
                hits.append(f"{rel}:{line} {label}")
                if worst is None or SEVERITY[severity] > SEVERITY[worst]:
                    worst = severity
    return obs(not hits, f"{len(hits)} debug or development setting(s) would ship to production." if hits
               else "No debug-mode settings found.", hits,
               "code-debug:" + ",".join(sorted(h.split(" ")[0] for h in hits)), worst)


def db_rules(p: Project) -> Observation:
    problems, looked = [], False
    created: dict[str, str] = {}
    secured: set[str] = set()
    for rel, text in p.files.items():
        if rel.endswith(".sql") and ("supabase" in rel or "migration" in rel):
            looked = True
            for m in re.finditer(r"create\s+table\s+(?:if\s+not\s+exists\s+)?(?:\"?public\"?\.)?\"?(\w+)\"?", text, re.I):
                created.setdefault(m.group(1).lower(), rel)
            for m in re.finditer(r"alter\s+table\s+(?:only\s+)?(?:\"?public\"?\.)?\"?(\w+)\"?\s+enable\s+row\s+level\s+security",
                                 text, re.I):
                secured.add(m.group(1).lower())
        name = rel.rsplit("/", 1)[-1]
        if name in ("firestore.rules", "storage.rules"):
            looked = True
            if re.search(r"allow\s+[\w\s,]*:\s*if\s+true\s*;|allow\s+(read|write)[\w\s,]*;", text):
                problems.append(f"{rel}: rules allow access with `if true` (anyone can read or write)")
        if name == "database.rules.json" and re.search(r"\"\.(read|write)\"\s*:\s*true", text):
            looked = True
            problems.append(f"{rel}: realtime database rules are open to everyone")
    problems += [f"{rel}: table `{table}` has no row level security" for table, rel in sorted(created.items())
                 if table not in secured]
    if not looked:
        if re.search(r"supabase|firebase", p.dependencies, re.I):
            return Observation(status="inconclusive", actual="Supabase or Firebase is used but no migrations or rules "
                               "files are in the folder. Check row level security / rules in the provider dashboard.")
        return Observation(status="not_applicable", actual="No Supabase migrations or Firebase rules found.")
    return obs(not problems, f"{len(problems)} database access rule problem(s)." if problems
               else "Every table enables row level security and rules require authentication.", problems,
               "code-db:" + ",".join(sorted(problems)))


def html_sinks(p: Project) -> Observation:
    hits = []
    for rel, text in p.source():
        if SANITIZER.search(text):
            continue
        for match in SINKS.finditer(text):
            hits.append(f"{rel}:{text[:match.start()].count(chr(10)) + 1} {match.group(0).strip()}")
    if hits:
        return Observation(status="inconclusive", actual=f"{len(hits)} place(s) render raw HTML without a sanitizer. "
                           "If any of them can contain user input, it is an XSS risk.", details=hits[:20])
    return obs(True, "No unsanitized raw-HTML rendering found.", [], "")


def sql(p: Project) -> Observation:
    hits = []
    for rel, text in p.source():
        for match in SQL_BUILD.finditer(text):
            hits.append(f"{rel}:{text[:match.start()].count(chr(10)) + 1} {redact(match.group(0).strip())[:80]}")
    return obs(not hits, f"{len(hits)} quer(ies) are built from strings." if hits
               else "No string-built SQL queries found.", hits,
               "code-sql:" + ",".join(sorted(h.split(" ")[0] for h in hits)))


def webhooks(p: Project) -> Observation:
    handlers = [(rel, text) for rel, text in p.source()
                if re.search(r"webhook", rel, re.I) and not rel.endswith((".json", ".yaml", ".yml", ".toml"))]
    payments = re.search(r"stripe|lemonsqueezy|paddle|razorpay|polar", p.dependencies, re.I)
    if not handlers:
        if payments:
            return Observation(status="inconclusive", actual="A payment library is installed but no webhook handler "
                               "file was found. If you receive payment webhooks, verify their signatures.")
        return Observation(status="not_applicable", actual="No payment webhooks found.")
    unverified = [rel for rel, text in handlers if not WEBHOOK_VERIFY.search(text)]
    return obs(not unverified, f"{len(unverified)} webhook handler(s) don't verify signatures." if unverified
               else f"{len(handlers)} webhook handler(s) verify signatures.",
               [f"{rel}: no signature verification" for rel in unverified], "code-webhooks:" + ",".join(unverified))


def monitoring(p: Project) -> Observation:
    if not p.dependencies:
        return Observation(status="not_applicable", actual="No package.json or Python requirements found.")
    ok = bool(MONITORING.search(p.dependencies))
    return obs(ok, "An error-monitoring SDK is installed." if ok else "No error-monitoring SDK is installed.",
               [] if ok else ["No Sentry, LogRocket, Bugsnag, Rollbar, Highlight or PostHog dependency"],
               "code-monitoring:none")


def rate_limiting(p: Project) -> Observation:
    if not p.dependencies:
        return Observation(status="not_applicable", actual="No package.json or Python requirements found.")
    if LIMITER.search(p.dependencies):
        return obs(True, "A rate-limiting library is installed.", [], "")
    return Observation(status="inconclusive", actual="No rate-limiting library is installed. If your host (Vercel, "
                       "Cloudflare, Supabase) rate-limits for you, this is fine; otherwise add one.")


SCANS = {
    "code-secrets": secrets_in_code, "code-env": env_files, "code-git-history": git_history,
    "code-public-env": public_env, "code-debug": debug, "code-db-rules": db_rules, "code-html-sinks": html_sinks,
    "code-sql": sql, "code-webhooks": webhooks, "code-monitoring": monitoring, "code-rate-limit": rate_limiting,
}


def scan(root: Path) -> tuple[dict[str, Observation], dict]:
    project = Project(root)
    results = {}
    for key, check in SCANS.items():
        try:
            results[key] = check(project)
        except Exception as error:  # noqa: BLE001 — one unreadable pattern must not stop the scan
            results[key] = Observation(status="inconclusive", actual=f"Scan failed ({type(error).__name__}).")
    return results, {"files": len(project.files), "git": project.git, "stack": project.stack(),
                     "env_files": len(project.env_files)}
