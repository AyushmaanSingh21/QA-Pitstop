"""The vibe-coder check catalogue: security, reliability, accessibility and performance.

Every check here is deterministic. Each one returns an Observation whose failure
signature is a stable list of paths or rules, so an independent replay in a
fresh context can confirm it. Plain-language guidance for the report and the
repair prompt lives next to each definition.
"""
from __future__ import annotations

import hashlib
import re
from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urljoin, urlsplit

from playwright.async_api import Error, Page

from . import localhttp
from .contracts import Check, Observation, Suite, local_origin
from .secrets import find


@dataclass(frozen=True)
class Item:
    id: str
    owner: str
    title: str
    expected: str
    category: str
    severity: str
    why: str
    fix: str
    tier: int = 0
    surface: str = "browser"
    stateful: bool = False


CATALOGUE: list[Item] = [
    # Secrets and configuration
    Item("sec-bundle-secrets", "locksmith", "Secrets shipped to the browser",
         "No server-only API keys appear in the HTML or JavaScript the site serves.", "Secrets", "High",
         "Anyone who opens your site can copy a key from the page source and spend your credit or read your data.",
         "Move the call that needs this key to a server route or serverless function, read the key there from an "
         "environment variable without a public prefix (NEXT_PUBLIC_, VITE_, EXPO_PUBLIC_, REACT_APP_), then revoke "
         "and replace the exposed key with the provider."),
    Item("sec-exposed-files", "locksmith", "Private files served by the web server",
         "Requests for /.env and /.git files return nothing.", "Secrets", "High",
         "A served .env or .git folder hands attackers your keys, database passwords and full source history.",
         "Serve only your build output folder (dist, build, .next or public). Never deploy the project root, add "
         ".env and .git to your deploy ignore list, and rotate every key that was in the exposed file."),
    Item("sec-source-maps", "locksmith", "Source maps in production",
         "Production JavaScript does not publish source maps.", "Configuration", "Low",
         "Source maps let anyone read your original source code, comments and internal routes.",
         "Disable production source maps (Vite: build.sourcemap false; Next.js: productionBrowserSourceMaps false), "
         "or upload them privately to your error-monitoring tool instead of serving them."),
    Item("sec-headers", "locksmith", "Security headers",
         "Pages send Content-Security-Policy, X-Content-Type-Options, clickjacking protection and Referrer-Policy.",
         "Browser policy", "Medium",
         "These headers stop injected scripts, clickjacking and MIME sniffing. Without them one small XSS bug "
         "becomes a full account takeover.",
         "Add the headers in your host or framework config (vercel.json / next.config headers(), netlify.toml, "
         "Express helmet(), FastAPI middleware). Start with: Content-Security-Policy: default-src 'self'; "
         "X-Content-Type-Options: nosniff; X-Frame-Options: DENY; Referrer-Policy: strict-origin-when-cross-origin."),
    Item("sec-cors", "locksmith", "Cross-origin access (CORS)",
         "Pages and APIs do not trust arbitrary websites.", "Browser policy", "Medium",
         "A permissive CORS policy lets any website read your users' data from your API while they are signed in.",
         "Replace wildcard or reflected Access-Control-Allow-Origin values with an explicit list of your own domains, "
         "and only send Access-Control-Allow-Credentials for those domains."),
    Item("sec-cookies", "locksmith", "Cookie protection",
         "Session cookies are HttpOnly and declare SameSite.", "Browser policy", "Medium",
         "Cookies readable by JavaScript can be stolen by any injected script; cookies without SameSite are sent "
         "with requests from other sites.",
         "Set session cookies with HttpOnly; SameSite=Lax (or Strict); Secure in production. Most auth libraries "
         "have an option for this; avoid storing session tokens in localStorage or JS-readable cookies."),
    Item("sec-csrf", "locksmith", "Cross-site request forgery",
         "Forms that change data carry a CSRF token or rely on SameSite cookies.", "Access control", "Medium",
         "Without CSRF protection another website can submit forms on your site as a signed-in user.",
         "Use your framework's CSRF protection (a hidden token in each POST form) and set SameSite=Lax on session "
         "cookies."),
    Item("sec-access", "locksmith", "Private pages require sign-in",
         "Admin and account pages redirect signed-out visitors to sign in or return 401/403.", "Access control",
         "High",
         "If a private page opens without signing in, anyone with the URL can see or change what it shows.",
         "Check the session on the server for every private route and API (middleware or a server-side guard), "
         "not only by hiding links in the UI. Redirect signed-out visitors to the sign-in page."),
    Item("sec-xss", "locksmith", "Script injection (XSS)",
         "Text typed into forms is displayed as text, never as HTML.", "Input handling", "High",
         "If user input becomes HTML, an attacker can run JavaScript in other users' browsers and take over their "
         "accounts.",
         "Render user input as text (React/Vue do this by default), remove dangerouslySetInnerHTML / v-html / "
         "innerHTML for user data or sanitize with DOMPurify, and escape values in server templates.",
         tier=3),
    Item("sec-sqli", "locksmith", "Database injection",
         "Quotes in form input never produce database errors.", "Input handling", "High",
         "A database error on a quote means input is pasted into SQL, so an attacker can read or delete your data.",
         "Use parameterized queries or your ORM's query builder everywhere; never build SQL with string "
         "concatenation or template strings. Return generic error pages instead of database messages.",
         tier=3),
    Item("sec-rate-limit", "locksmith", "Sign-in rate limiting",
         "Repeated failed sign-ins are slowed down or rejected with HTTP 429.", "Abuse", "Medium",
         "Without a limit, bots can guess passwords and run up your email, SMS or AI bills.",
         "Add rate limiting to sign-in, sign-up, password reset and any AI or email endpoint (express-rate-limit, "
         "@upstash/ratelimit, slowapi, or your host's firewall rules).", tier=3),
    Item("rel-input-validation", "wrench", "Input validation",
         "Very long or unexpected form input is rejected politely without server errors.", "Input handling",
         "Medium",
         "Unvalidated input crashes pages, corrupts data and is the first step of most attacks.",
         "Validate every field on the server (length, type, format) with a schema library such as zod or "
         "pydantic, and show a friendly message for invalid input.", tier=2),
    # Reliability
    Item("rel-api-failure", "wrench", "Handles failed API requests",
         "When the API fails, the page shows an error message instead of breaking.", "Reliability", "Medium",
         "APIs fail in production. Without handling, users see a blank or frozen page and leave.",
         "Wrap data fetching in try/catch (or check response.ok), show a short error message with a retry button, "
         "and add an error boundary around data-driven sections."),
    Item("rel-loading", "wrench", "Loading states",
         "While data loads, the page shows a spinner, skeleton or loading message.", "Reliability", "Low",
         "Without a loading state, slow connections look like a broken page and users click twice.",
         "Track a loading flag for each request and render a spinner or skeleton (with aria-busy) until data "
         "arrives."),
    Item("rel-console", "wrench", "Console and runtime errors",
         "Pages load without JavaScript errors.", "Reliability", "Medium",
         "Uncaught errors usually mean something on the page silently stopped working.",
         "Open the browser console on the listed pages, fix each error at its source, and add error monitoring so "
         "you hear about new ones."),
    # Experience
    Item("ux-mobile", "polish", "Mobile and tablet layout",
         "Every page fits 375px and 768px screens without sideways scrolling and declares a viewport.",
         "Responsive design", "Medium",
         "Most visitors are on phones; sideways scrolling makes a site feel broken.",
         "Add <meta name=\"viewport\" content=\"width=device-width, initial-scale=1\">, replace fixed widths with "
         "max-width: 100% or responsive grid/flex layouts, and test at 375px."),
    Item("ux-a11y", "polish", "Accessibility",
         "Pages have no serious or critical axe-core accessibility violations.", "Accessibility", "Medium",
         "Accessibility issues lock out screen-reader and keyboard users and often break SEO.",
         "Fix each listed rule: label every input, give icon buttons an aria-label, add alt text to images, and "
         "meet colour-contrast minimums."),
    Item("perf-load", "polish", "Loading performance",
         "Largest content appears within 4s, layout shift stays under 0.25 and JavaScript stays under 1.5 MB.",
         "Performance", "Low",
         "Slow or jumpy pages lose visitors and rank lower in search.",
         "Code-split large routes, lazy-load heavy components and images, set width/height on images, and remove "
         "unused dependencies."),
]

PROJECT: list[Item] = [
    Item("code-secrets", "locksmith", "API keys in source code",
         "No server-only keys are written into source files.", "Secrets", "High",
         "Keys in code end up in git, screenshots and AI chats, and are easy to leak.",
         "Move each key into an environment variable read on the server, revoke and replace the key with the "
         "provider, and commit only an .env.example with placeholder values.", surface="project"),
    Item("code-env", "locksmith", "Environment files kept out of git",
         ".env files are listed in .gitignore and are not committed.", "Secrets", "High",
         "A committed .env file publishes every key to anyone who can see the repository, forever.",
         "Add .env* (except .env.example) to .gitignore, remove the file from git with `git rm --cached .env`, "
         "and rotate the keys it contained.", surface="project"),
    Item("code-git-history", "locksmith", "Keys in git history",
         "Earlier commits do not contain server-only keys.", "Secrets", "High",
         "Deleting a key from the latest code does not remove it from history; anyone with the repo can find it.",
         "Revoke and replace each listed key with its provider. Optionally rewrite history with git filter-repo, "
         "but rotation is what actually protects you.", surface="project"),
    Item("code-public-env", "locksmith", "Secrets behind public env prefixes",
         "No secret-looking variable uses a browser-exposed prefix.", "Secrets", "High",
         "Variables starting with NEXT_PUBLIC_, VITE_, EXPO_PUBLIC_ or REACT_APP_ are copied into the JavaScript "
         "every visitor downloads.",
         "Rename the variable without the public prefix and use it only in server code (API routes, server "
         "actions, backend functions).", surface="project"),
    Item("code-debug", "locksmith", "Debug mode and production settings",
         "Debug mode and production source maps are off.", "Configuration", "Medium",
         "Debug pages show stack traces, settings and sometimes an interactive console to anyone.",
         "Turn debug off in production config (DEBUG=False, app.run without debug=True, NODE_ENV=production) and "
         "disable production source maps.", surface="project"),
    Item("code-db-rules", "locksmith", "Database access rules",
         "Supabase tables enable row level security and Firebase rules are not open to everyone.",
         "Access control", "High",
         "Without row level security or locked-down rules, anyone with your public client key can read or edit "
         "every row.",
         "Enable RLS on every table (`alter table … enable row level security;`) with policies such as "
         "`auth.uid() = user_id`, and replace `allow read, write: if true` with rules that check request.auth.",
         surface="project"),
    Item("code-html-sinks", "locksmith", "Raw HTML rendering",
         "User data is never rendered as raw HTML without sanitizing.", "Input handling", "Medium",
         "Rendering raw HTML is how most XSS bugs happen in React, Vue and Svelte apps.",
         "Render text normally, or sanitize with DOMPurify before using dangerouslySetInnerHTML, v-html, {@html} "
         "or innerHTML.", surface="project"),
    Item("code-sql", "locksmith", "SQL built from strings",
         "Database queries use parameters instead of string building.", "Input handling", "High",
         "Building SQL from strings with user input allows SQL injection.",
         "Use parameter placeholders (? or $1) or your ORM, and never interpolate request values into SQL text.",
         surface="project"),
    Item("code-webhooks", "locksmith", "Payment webhook verification",
         "Payment webhook handlers verify the provider's signature.", "Payments", "High",
         "An unverified webhook lets anyone mark orders as paid or upgrade accounts for free.",
         "Verify every webhook with the provider SDK (Stripe: stripe.webhooks.constructEvent with the raw body and "
         "STRIPE_WEBHOOK_SECRET) and make handlers idempotent.", surface="project"),
    Item("code-monitoring", "wrench", "Error monitoring",
         "An error-monitoring SDK reports production errors.", "Reliability", "Low",
         "Without monitoring you only learn about crashes when users complain.",
         "Add Sentry (or a similar tool) to the frontend and backend and set up alerts.", surface="project"),
    Item("code-rate-limit", "locksmith", "Rate limiting in code",
         "A rate-limiting library or middleware protects sensitive endpoints.", "Abuse", "Medium",
         "Unlimited endpoints let bots brute-force logins and run up AI or email costs.",
         "Add rate limiting middleware to auth and expensive endpoints, or confirm your host's firewall does it.",
         surface="project"),
]

MANUAL = [
    ("HTTPS everywhere", "Your host must redirect http:// to https:// and send Strict-Transport-Security. PitStop "
     "tests on localhost, where HTTPS cannot be checked."),
    ("Spending caps", "Set monthly budget limits and alerts on every paid API (OpenAI, Gemini, Anthropic, Twilio, "
     "Vercel, Supabase) so a leaked key or bot cannot run up an unlimited bill."),
    ("Dependency vulnerabilities", "Run `npm audit` (or `pnpm audit`) and `pip-audit`, update vulnerable packages, "
     "and enable Dependabot or Renovate."),
    ("Database backups", "Turn on automatic backups or point-in-time recovery for your production database and "
     "restore one backup to confirm it works."),
    ("Rollback plan", "Know how to redeploy the previous version in one step (Vercel/Netlify instant rollback, a "
     "tagged release) and keep database migrations reversible."),
    ("Secure file uploads", "If users upload files: check type and size on the server, store uploads outside the "
     "web root or in private object storage, and never serve them from your own domain as HTML."),
]

BY_ID = {item.id: item for item in [*CATALOGUE, *PROJECT]}
PRIVATE = re.compile(r"/(admin|dashboard|account|settings|profile|billing|orders|users|internal|manage)(/|$)", re.I)
DB_ERROR = re.compile(r"SQL syntax|sqlite3?\.|SQLITE_ERROR|OperationalError|unterminated quoted string|"
                      r"syntax error at or near|psycopg|PG::|mysql_fetch|ORA-\d{5}|Unclosed quotation mark|"
                      r"SequelizeDatabaseError|PrismaClient\w*Error|QueryFailedError", re.I)
ERROR_WORDS = re.compile(r"error|failed|couldn.?t|could not|unable|try again|went wrong|oops|unavailable|"
                         r"problem", re.I)
PROBE_ORIGIN = "http://pitstop-cross-origin.invalid"
MARKER = "pitstop-xprobe"


def plan_items(suite: Suite, project: bool) -> list[Item]:
    items = [i for i in CATALOGUE if i.tier <= suite.tier]
    if project:
        items += PROJECT
    return items


def to_check(item: Item, path: str) -> Check:
    return Check(id=item.id, owner=item.owner, title=item.title, path=path, expected=item.expected,
                 steps=[f"Open {path} in a new browser context." if item.surface == "browser"
                        else "Read the granted project folder (read-only).", item.expected],
                 severity=item.severity, stateful=item.stateful, category=item.category, surface=item.surface)


def guidance(check_id: str) -> dict | None:
    item = BY_ID.get(check_id)
    return {"why": item.why, "fix": item.fix, "category": item.category} if item else None


def obs(ok: bool, actual: str, signature: str, details: list[str] | None = None, severity=None) -> Observation:
    return Observation(status="passed" if ok else "failed", actual=actual,
                       signature=None if ok else signature, details=details or [], severity=None if ok else severity)


def na(actual: str) -> Observation:
    return Observation(status="not_applicable", actual=actual)


def unsure(actual: str, details: list[str] | None = None) -> Observation:
    return Observation(status="inconclusive", actual=actual, details=details or [])


def digest(parts: list[str]) -> str:
    return hashlib.sha256("\n".join(sorted(parts)).encode()).hexdigest()[:12]


class Context:
    def __init__(self, page: Page, suite: Suite, ctx: dict):
        self.page, self.suite = page, suite
        self.origin = local_origin(suite.url)
        self.entry = urlsplit(suite.url).path or "/"
        self.base = self.entry if self.entry.endswith("/") else self.entry.rsplit("/", 1)[0] + "/"
        self.discovery = ctx.get("discovery") or {}
        self.pages: dict = self.discovery.get("pages") or {self.entry: {"forms": [], "api": [], "dev": None}}
        self.dev = self.discovery.get("dev_server")
        self.scope = ctx["scope"]

    async def get(self, path: str, **kwargs) -> localhttp.Response:
        return await localhttp.request(self.origin, path, **kwargs)

    async def goto(self, path: str, wait: str = "load"):
        response = await self.page.goto(self.origin + path, wait_until=wait, timeout=8000)
        try:
            await self.page.wait_for_load_state("networkidle", timeout=2000)
        except Error:
            pass
        return response

    def forms(self, predicate=lambda form: True) -> list[tuple[str, dict]]:
        return [(path, form) for path, facts in self.pages.items() for form in facts.get("forms", [])
                if form.get("fields") and predicate(form)][:5]


async def fill_form(page: Page, index: int, text: str):
    """Fill one form with probe values and submit it. Returns False when it could not be submitted."""
    form = page.locator("form").nth(index)
    fields = form.locator("input:not([type=hidden]):not([type=submit]):not([type=button]), textarea")
    for i in range(min(await fields.count(), 12)):
        field = fields.nth(i)
        kind = (await field.get_attribute("type") or "text").lower()
        value = {"email": "pitstop-probe@example.com", "password": "PitStop-probe-1", "number": "1",
                 "url": "https://example.com", "tel": "5550100", "date": "2026-01-01"}.get(kind, text)
        if kind in ("checkbox", "radio", "file", "range", "color", "image", "reset"):
            continue
        try:
            if await field.is_visible() and await field.is_editable():
                await field.fill(value, timeout=2000)
        except Error:
            continue
    try:
        # Mark the current document so a navigating submit can be told apart from an in-page one; otherwise the
        # old page already counts as "loaded" and the check would read it before the response arrives.
        await page.evaluate("() => { window.__pitstopSubmitted = true }")
        await form.evaluate("f => f.requestSubmit ? f.requestSubmit() : f.submit()")
    except Error:
        pass  # A navigating submit can destroy the evaluation context.
    try:
        await page.wait_for_function("() => !window.__pitstopSubmitted", timeout=1500, polling=50)
    except Error:
        pass  # Navigated (context destroyed), or the app handled the submit in place.
    try:
        await page.wait_for_load_state("load", timeout=5000)
        await page.wait_for_load_state("networkidle", timeout=2000)
    except Error:
        pass


def parse_cookie(header: str) -> tuple[str, set[str], str | None]:
    parts = [p.strip() for p in header.split(";")]
    name = parts[0].split("=", 1)[0]
    attrs = {p.split("=", 1)[0].lower() for p in parts[1:]}
    same = next((p.split("=", 1)[1].lower() for p in parts[1:] if p.lower().startswith("samesite=")), None)
    return name, attrs, same


# --------------------------------------------------------------------- checks

async def bundle_secrets(c: Context) -> Observation:
    sources = [c.entry, *[p for p in c.pages if p != c.entry][:4], *c.discovery.get("scripts", [])][:40]
    hits = []
    for path in dict.fromkeys(sources):
        try:
            response = await c.get(path)
        except OSError:
            continue
        for secret in find(response.text):
            hits.append(f"{secret.kind} in {path}: {secret.redacted}")
    return obs(not hits, f"Found {len(hits)} server-only key(s) in files sent to every visitor." if hits
               else f"Scanned {len(set(sources))} page and script file(s); no server-only keys found.",
               "bundle:" + digest(hits), hits)


async def exposed_files(c: Context) -> Observation:
    checks = {".env": "env", ".env.local": "env", ".env.production": "env", ".git/config": "git", ".git/HEAD": "head"}
    exposed = []
    for folder in dict.fromkeys(["/", c.base]):
        for name, kind in checks.items():
            try:
                response = await c.get(folder + name)
            except OSError:
                continue
            body = response.text
            if response.status != 200 or "text/html" in response.content_type:
                continue
            if ((kind == "env" and re.search(r"^[A-Z][A-Z0-9_]{2,}\s*=", body, re.M))
                    or (kind == "git" and "[core]" in body) or (kind == "head" and body.startswith("ref: "))):
                exposed.append(folder + name)
    return obs(not exposed, f"{len(exposed)} private file(s) can be downloaded by anyone." if exposed
               else "No .env or .git files are served.", "exposed:" + ",".join(exposed), exposed)


async def source_maps(c: Context) -> Observation:
    scripts = c.discovery.get("scripts", [])[:15]
    if not scripts:
        return na("No same-origin scripts were loaded.")
    if c.dev:
        return unsure(f"{c.dev} development server detected; it serves source maps by design. Rerun against a "
                      "production build to check this.")
    maps = []
    for path in scripts:
        try:
            script = await c.get(path)
            match = re.search(r"sourceMappingURL=([^\s'\"*]+)", script.text[-600:])
            target = urlsplit(urljoin(c.origin + path, match.group(1))).path if match else path + ".map"
            response = await c.get(target)
        except (OSError, ValueError):
            continue
        if response.status == 200 and '"mappings"' in response.text[:5000]:
            maps.append(target)
    return obs(not maps, f"{len(maps)} source map(s) publish your original source code." if maps
               else f"No source maps found for {len(scripts)} script(s).", "maps:" + ",".join(sorted(maps)), maps,
               "Low")


async def headers(c: Context) -> Observation:
    response = await c.get(c.entry)
    csp = response.header("content-security-policy") or ""
    missing = []
    if not csp:
        missing.append("Content-Security-Policy")
    if (response.header("x-content-type-options") or "").lower() != "nosniff":
        missing.append("X-Content-Type-Options: nosniff")
    if (response.header("x-frame-options") or "").upper() not in ("DENY", "SAMEORIGIN") and "frame-ancestors" not in csp:
        missing.append("Clickjacking protection (X-Frame-Options or CSP frame-ancestors)")
    if not response.header("referrer-policy"):
        missing.append("Referrer-Policy")
    if missing and c.dev:
        return unsure(f"{c.dev} development server detected. Headers are usually set by your production host, so "
                      "rerun against a production build (for example `npm run build` then `npm run preview`).",
                      ["Missing on the dev server: " + m for m in missing])
    return obs(not missing, f"Missing {len(missing)} of 4 security headers on {c.entry}." if missing
               else "All four baseline security headers are present.", "headers:" + ",".join(missing),
               ["Missing: " + m for m in missing])


async def cors(c: Context) -> Observation:
    targets = list(dict.fromkeys([c.entry, *c.discovery.get("api_calls", [])]))[:5]
    issues, credentialed = [], False
    for path in targets:
        for method in ("GET", "OPTIONS"):
            extra = {"Access-Control-Request-Method": "POST"} if method == "OPTIONS" else {}
            try:
                response = await c.get(path, method=method, headers={"Origin": PROBE_ORIGIN, **extra})
            except OSError:
                continue
            allowed = response.header("access-control-allow-origin")
            creds = (response.header("access-control-allow-credentials") or "").lower() == "true"
            if allowed == PROBE_ORIGIN or (allowed == "*" and creds):
                credentialed |= creds
                issues.append(f"{method} {path} trusts any website{' and allows cookies' if creds else ''}")
                break
    return obs(not issues, f"{len(issues)} endpoint(s) accept requests from any website." if issues
               else f"{len(targets)} endpoint(s) do not trust unknown websites.", "cors:" + ",".join(issues), issues,
               "High" if credentialed else "Medium")


async def cookies(c: Context) -> Observation:
    seen: dict[str, tuple[set[str], str | None]] = {}
    for path in list(c.pages)[:5]:
        try:
            response = await c.get(path)
        except OSError:
            continue
        for header in response.all("set-cookie"):
            name, attrs, same = parse_cookie(header)
            seen[name] = (attrs, same)
    for cookie in await c.page.context.cookies():
        seen.setdefault(cookie["name"], (set() if not cookie["httpOnly"] else {"httponly"},
                                         None if cookie["sameSite"] == "None" else cookie["sameSite"].lower()))
    if not seen:
        return na("No cookies were set on the pages PitStop could open without signing in.")
    issues = []
    for name, (attrs, same) in sorted(seen.items()):
        sensitive = re.search(r"sess|sid|token|auth|jwt|login|remember|user", name, re.I)
        if sensitive and "httponly" not in attrs:
            issues.append(f"{name}: readable by JavaScript (add HttpOnly)")
        if sensitive and same is None:
            issues.append(f"{name}: no SameSite attribute")
    note = " Secure can't be verified on http://localhost; set it for production."
    return obs(not issues, f"{len(issues)} cookie problem(s) found.{note}" if issues
               else f"{len(seen)} cookie(s) checked.{note}", "cookies:" + ",".join(issues), issues)


async def csrf(c: Context) -> Observation:
    posts = c.forms(lambda f: f["method"] == "post")
    if not posts:
        return na("No forms that send data (POST) were found.")
    missing = [f"{path} form #{form['index'] + 1}" for path, form in posts if not form["token"]]
    if not missing:
        return obs(True, f"All {len(posts)} POST form(s) carry a CSRF token.", "")
    explicit = False
    for path, _ in posts:
        try:
            response = await c.get(path)
        except OSError:
            continue
        explicit |= any(parse_cookie(h)[2] in ("lax", "strict") for h in response.all("set-cookie"))
    if explicit:
        return obs(True, "POST forms have no CSRF token but session cookies declare SameSite.", "", missing)
    return obs(False, f"{len(missing)} POST form(s) have no CSRF token and cookies don't declare SameSite.",
               "csrf:" + ",".join(missing), missing)


LOGIN_SIGNAL = """() => ({
  final: location.pathname,
  password: !!document.querySelector('input[type=password]'),
  heading: [...document.querySelectorAll('h1,h2')].some(h => /sign ?in|log ?in|login|unauthori[sz]ed|access denied/i.test(h.innerText)),
  text: document.body ? document.body.innerText.trim().length : 0,
})"""


async def access(c: Context) -> Observation:
    declared = c.suite.protected_paths
    found = [p for p in c.pages if PRIVATE.search(p)]
    guesses = [c.base + "admin", c.base + "dashboard"] + (["/admin"] if c.base != "/" else [])
    candidates = list(dict.fromkeys([*declared, *found, *guesses]))[:8]
    open_pages, checked = [], 0
    for path in candidates:
        try:
            response = await c.goto(path)
        except Error:
            continue
        status = response.status if response else 0
        if status == 404 and path not in declared:
            continue
        checked += 1
        info = await c.page.evaluate(LOGIN_SIGNAL)
        final = c.scope.redirects.get(path, info["final"])
        guarded = (status in (401, 403) or info["password"] or info["heading"] or final.startswith("external:")
                   or (final != path and re.search(r"login|sign-?in|auth", final, re.I)))
        if not guarded and status < 400 and info["text"] > 0:
            open_pages.append(path)
    if not checked:
        return na("No admin, account or declared private pages were found.")
    sure = [p for p in open_pages if p in declared or re.search(r"/admin", p, re.I)]
    unsure_pages = [p for p in open_pages if p not in sure]
    if sure:
        return obs(False, f"{len(sure)} private page(s) open without signing in.", "access:" + ",".join(sure),
                   [f"{p} opened while signed out" for p in sure]
                   + [f"{p} also opened while signed out; is it meant to be public?" for p in unsure_pages])
    if unsure_pages:
        return unsure("These pages look private but opened without signing in. Tell PitStop whether they should "
                      "be protected (add them as protected pages) to get a firm answer.",
                      [f"{p} opened while signed out" for p in unsure_pages])
    return obs(True, f"{checked} private-looking page(s) asked signed-out visitors to sign in.", "")


async def xss(c: Context) -> Observation:
    forms = c.forms()
    if not forms:
        return na("No forms were found to test.")
    payload = f'"><{MARKER}>pitstop</{MARKER}>'
    injected = []
    for path, form in forms:
        await c.goto(path)
        await fill_form(c.page, form["index"], payload)
        if await c.page.locator(MARKER).count():
            injected.append(f"{path} form #{form['index'] + 1}")
            continue
        await c.goto(path)  # Stored injection shows up when the page is opened again.
        if await c.page.locator(MARKER).count():
            injected.append(f"{path} form #{form['index'] + 1} (stored)")
    return obs(not injected, f"Typed HTML was rendered as real markup in {len(injected)} form(s)." if injected
               else f"Typed HTML stayed text in {len(forms)} form(s).", "xss:" + ",".join(injected), injected)


async def sqli(c: Context) -> Observation:
    forms = c.forms()
    if not forms:
        return na("No forms were found to test.")
    leaks = []
    for path, form in forms:
        await c.goto(path)
        await fill_form(c.page, form["index"], "pitstop'\"")
        text = await c.page.evaluate("() => document.body ? document.body.innerText : ''")
        if match := DB_ERROR.search(text):
            leaks.append(f"{path} form #{form['index'] + 1}: page showed “{match.group(0)}”")
    return obs(not leaks, f"A quote in form input produced a database error in {len(leaks)} form(s)." if leaks
               else f"Quotes in {len(forms)} form(s) produced no database errors.",
               "sqli:" + ",".join(sorted(l.split(":")[0] for l in leaks)), leaks)


async def input_validation(c: Context) -> Observation:
    forms = c.forms()
    if not forms:
        return na("No forms were found to test.")
    broken = []
    for path, form in forms:
        await c.goto(path)
        before, errors = len(c.scope.responses), len(c.scope.errors)
        await fill_form(c.page, form["index"], "x" * 5000)
        statuses = [s for _, _, s in c.scope.responses[before:]]
        if any(s >= 500 for s in statuses) or any(e.startswith("Uncaught") for e in c.scope.errors[errors:]):
            broken.append(f"{path} form #{form['index'] + 1}: server error or crash on 5,000-character input")
    return obs(not broken, f"{len(broken)} form(s) crashed on oversized input." if broken
               else f"{len(forms)} form(s) handled oversized input without server errors.",
               "validation:" + ",".join(sorted(b.split(":")[0] for b in broken)), broken)


async def rate_limit(c: Context) -> Observation:
    logins = c.forms(lambda f: f["password"])
    if not logins:
        return na("No sign-in form was found.")
    path, form = logins[0]
    before = len(c.scope.responses)
    for _ in range(12):
        await c.goto(path)
        await fill_form(c.page, form["index"], "pitstop-probe")
    attempts = [(m, p, s) for m, p, s in c.scope.responses[before:] if m != "GET"]
    statuses = [s for _, _, s in attempts]
    if 429 in statuses:
        return obs(True, f"Sign-in started returning 429 after {statuses.index(429)} attempt(s).", "")
    if not attempts:
        return unsure("PitStop could not see the sign-in request. If sign-in calls a third-party service, check "
                      "its rate limits there.")
    summary = ", ".join(f"{s}×{statuses.count(s)}" for s in sorted(set(statuses)))
    return obs(False, f"{len(statuses)} failed sign-ins in a row were all accepted ({summary}).",
               f"ratelimit:{path}", [f"{path}: 12 rapid sign-in attempts, statuses {summary}"])


def api_page(c: Context) -> str | None:
    ranked = sorted(c.pages.items(), key=lambda kv: -len(kv[1].get("api", [])))
    return ranked[0][0] if ranked and ranked[0][1].get("api") else None


async def api_failure(c: Context) -> Observation:
    path = api_page(c)
    if not path:
        return na("The pages inspected made no API requests.")
    c.scope.intercept = "fail"
    errors = len(c.scope.errors)
    await c.goto(path)
    await c.page.wait_for_timeout(800)
    text = await c.page.evaluate("() => document.body ? document.body.innerText.trim() : ''")
    uncaught = [e for e in c.scope.errors[errors:] if e.startswith("Uncaught")]
    problems = []
    if uncaught:
        problems.append("JavaScript crashed: " + uncaught[0][:160])
    if len(text) < 15:
        problems.append("The page went blank")
    elif not ERROR_WORDS.search(text):
        problems.append("No error message was shown to the user")
    return obs(not problems, f"With API requests failing on {path}: " + "; ".join(problems) + "." if problems
               else f"With API requests failing on {path}, the page showed an error message.",
               "apifail:" + path + ":" + ",".join(p.split(":")[0] for p in problems), problems)


LOADING = """() => {
  const sel = '[aria-busy="true"],[role=progressbar],progress,.animate-spin,.animate-pulse,[class*="spinner" i],' +
              '[class*="skeleton" i],[class*="loading" i],[class*="loader" i],[class*="shimmer" i]';
  const el = [...document.querySelectorAll(sel)].find(e => e.checkVisibility ? e.checkVisibility() : true);
  const text = /\\b(loading|please wait|fetching)\\b/i.test(document.body ? document.body.innerText : '');
  return el ? el.tagName.toLowerCase() : text ? 'text' : null;
}"""


async def loading(c: Context) -> Observation:
    path = api_page(c)
    if not path:
        return na("The pages inspected made no API requests.")
    c.scope.intercept = "slow"
    await c.page.goto(c.origin + path, wait_until="domcontentloaded", timeout=8000)
    await c.page.wait_for_timeout(900)
    indicator = await c.page.evaluate(LOADING)
    return obs(bool(indicator), f"While data loaded on {path}, the page showed a loading indicator." if indicator
               else f"For 2.5 seconds of loading on {path}, nothing told the user data was on its way.",
               "loading:" + path, [] if indicator else [f"{path}: no spinner, skeleton or loading text"], "Low")


async def console(c: Context) -> Observation:
    found = []
    for path in list(c.pages)[:6]:
        start = len(c.scope.errors)
        try:
            await c.goto(path)
        except Error:
            continue
        for error in c.scope.errors[start:]:
            if re.search(r"favicon|status of 40[13]", error):
                continue
            found.append(f"{path}: {error}")
    return obs(not found, f"{len(found)} JavaScript error(s) on {len({f.split(':')[0] for f in found})} page(s)."
               if found else "No JavaScript errors on the pages inspected.",
               "console:" + digest([re.sub(r"\d+", "#", f) for f in found]), found[:10])


async def mobile(c: Context) -> Observation:
    problems = []
    for path, facts in list(c.pages.items())[:6]:
        if not facts.get("viewport_meta", True):
            problems.append(f"{path}: no viewport meta tag")
        for width in (375, 768):
            await c.page.set_viewport_size({"width": width, "height": 812})
            try:
                await c.goto(path)
            except Error:
                continue
            inner, content = await c.page.evaluate("() => [innerWidth, document.documentElement.scrollWidth]")
            if content > inner + 1:
                problems.append(f"{path} at {width}px: page is {content}px wide")
    return obs(not problems, f"{len(problems)} layout problem(s) on small screens." if problems
               else "Every page fits 375px and 768px screens.", "mobile:" + ",".join(
                   re.sub(r" is \d+px", "", p) for p in problems), problems)


AXE = Path(__file__).resolve().parents[1] / "node_modules/axe-core/axe.min.js"


async def a11y(c: Context) -> Observation:
    if not AXE.is_file():
        return unsure("The pinned axe-core library is unavailable in this runner.")
    serious, minor = [], 0
    for path in list(c.pages)[:5]:
        try:
            await c.goto(path)
            await c.page.add_script_tag(path=str(AXE))
            result = await c.page.evaluate("""async () => (await axe.run(document, {
              runOnly: {type: 'tag', values: ['wcag2a', 'wcag2aa', 'wcag21a', 'wcag21aa']}, iframes: false
            })).violations.map(v => ({id: v.id, impact: v.impact, help: v.help, count: v.nodes.length}))""")
        except Error:
            continue
        for v in result:
            if v["impact"] in ("serious", "critical"):
                serious.append(f"{path}: {v['id']} ({v['count']}×, {v['impact']}) — {v['help']}")
            else:
                minor += 1
    extra = f" Plus {minor} moderate or minor issue(s)." if minor else ""
    return obs(not serious, f"{len(serious)} serious accessibility issue(s).{extra}" if serious
               else f"No serious or critical accessibility issues.{extra}",
               "a11y:" + ",".join(sorted(s.split(" (")[0] for s in serious)), serious)


VITALS = """() => new Promise(resolve => {
  let lcp = 0, cls = 0;
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) lcp = Math.max(lcp, e.renderTime || e.loadTime || e.startTime) }).observe({type: 'largest-contentful-paint', buffered: true}) } catch {}
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) cls += e.value }).observe({type: 'layout-shift', buffered: true}) } catch {}
  setTimeout(() => {
    const nav = performance.getEntriesByType('navigation')[0];
    resolve({lcp: Math.round(lcp), cls: Math.round(cls * 1000) / 1000, load: Math.round(nav ? nav.loadEventEnd : 0)});
  }, 400);
})"""


async def performance(c: Context) -> Observation:
    await c.page.wait_for_timeout(300)
    vitals = await c.page.evaluate(VITALS)
    js = c.scope.script_bytes
    summary = (f"Largest content {vitals['lcp'] or 'n/a'} ms, layout shift {vitals['cls']}, load "
               f"{vitals['load']} ms, JavaScript {js / 1_000_000:.2f} MB on {c.entry} (local, indicative).")
    if c.dev:
        return unsure(f"{c.dev} development server detected; development builds are much larger and slower than "
                      f"production. {summary}")
    slow = [name for name, bad in (("lcp", vitals["lcp"] > 4000), ("cls", vitals["cls"] > 0.25),
                                   ("js", js > 1_500_000)) if bad]
    return obs(not slow, summary, "perf:" + ",".join(slow), [summary], "Low")


CHECKS = {
    "sec-bundle-secrets": bundle_secrets, "sec-exposed-files": exposed_files, "sec-source-maps": source_maps,
    "sec-headers": headers, "sec-cors": cors, "sec-cookies": cookies, "sec-csrf": csrf, "sec-access": access,
    "sec-xss": xss, "sec-sqli": sqli, "sec-rate-limit": rate_limit, "rel-input-validation": input_validation,
    "rel-api-failure": api_failure, "rel-loading": loading, "rel-console": console, "ux-mobile": mobile,
    "ux-a11y": a11y, "perf-load": performance,
}


async def evaluate(page: Page, suite: Suite, check: Check, status: int, ctx: dict) -> Observation:
    if not 200 <= status < 400:
        return Observation(status="blocked", actual=f"The entry page returned HTTP {status}.")
    result = await CHECKS[check.id](Context(page, suite, ctx))
    if result.status == "failed" and result.severity is None:
        result.severity = check.severity
    return result
