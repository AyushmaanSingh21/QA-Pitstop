"""Bounded browser observations for an explicitly approved local development origin."""

from __future__ import annotations

import asyncio
import html
import re
from contextlib import asynccontextmanager
from pathlib import Path
from time import monotonic
from urllib.parse import urljoin, urlsplit

from playwright.async_api import (
    Browser,
    Error,
    Page,
    Route,
    expect,
)
from playwright.async_api import (
    TimeoutError as BrowserTimeout,
)

from .contracts import Check, Observation, Suite, local_origin

AXE = Path(__file__).resolve().parents[1] / "node_modules/axe-core/axe.min.js"
ACTION_TIMEOUT = 2000


class Unavailable(Exception):
    """A prerequisite or environment prevented a meaningful assertion."""


# Development-server chatter that says nothing about the inspected application.
DEV_NOISE = re.compile(r"\[vite\]|\[HMR\]|webpack-dev-server|webpack-hmr|Fast Refresh|ERR_BLOCKED_BY_CLIENT|"
                       r"Download the React DevTools", re.I)


class Scope:
    def __init__(self, suite: Suite):
        self.origin = local_origin(suite.url)
        self.full = suite.catalogue == "full"
        self.tier = suite.tier
        self.documents = {
            urlsplit(suite.url).path or "/",
            *(j.path for j in suite.journeys),
            *(path for o in [*suite.oracles, *suite.proposed] for path in o.paths),
        }
        self.requests = self.console_errors = self.network_errors = 0
        self.blocked = False
        self.limit = 800 if self.full else 40
        self.external: set[str] = set()
        self.api_calls: list[str] = []
        self.scripts: list[str] = []
        self.script_bytes = 0
        self.errors: list[str] = []
        self.responses: list[tuple[str, str, int]] = []
        # Where a redirecting path ended up: a local path, or "external:<host>" for an off-site redirect.
        self.redirects: dict[str, str] = {}
        # Set by resilience checks: "fail" answers API calls with 500, "slow" delays them.
        self.intercept: str | None = None

    def _permitted(self, request, parts) -> bool:
        same = local_origin(request.url) == self.origin
        if self.full:
            if not same:
                self.external.add(parts.hostname or "")
                return False
            return self.requests <= self.limit and (request.method in ("GET", "HEAD") or self.tier >= 2)
        return (
            same
            and request.method == "GET"
            and self.requests <= 40
            and request.resource_type in {"document", "script", "stylesheet", "image", "font"}
            and (request.resource_type != "document" or (parts.path in self.documents and not parts.query))
        )

    async def route(self, route: Route):
        request = route.request
        self.requests += 1
        try:
            parts = urlsplit(request.url)
            try:
                permitted = self._permitted(request, parts)
            except ValueError:
                permitted = False
                if self.full:
                    self.external.add(parts.hostname or parts.scheme)
            if not permitted:
                if self.full and parts.hostname and request.resource_type != "document" and (
                        self.requests <= self.limit and request.method in ("GET", "HEAD")):
                    # Third-party assets are recorded and skipped without invalidating the check.
                    await route.abort("blockedbyclient")
                    return
                raise Unavailable()
            api = request.resource_type in ("fetch", "xhr")
            if api and request.method == "GET":
                self.api_calls.append(parts.path)
            if api and self.intercept == "fail":
                await route.fulfill(status=500, content_type="application/json",
                                    body='{"error":"PitStop simulated a server failure"}')
                return
            if api and self.intercept == "slow":
                await asyncio.sleep(2.5)
            if self.full:
                await self._forward(route, request, parts)
                return
            # Direct browser traffic has a closed proxy. Fetch approved resources
            # without a redirect chain, browser cookies, or inherited auth headers.
            # Resolve the localhost alias to loopback here, independently of DNS.
            address = (
                parts._replace(netloc=f"127.0.0.1:{parts.port or 80}").geturl()
                if parts.hostname == "localhost"
                else request.url
            )
            response = await route.fetch(
                url=address,
                max_redirects=0,
                timeout=3500,
                headers={"accept": "*/*", "host": parts.netloc},
            )
            if 300 <= response.status < 400 or response.status in (401, 403, 407, 429):
                raise Unavailable()
            if request.resource_type != "document" and response.status >= 400:
                self.network_errors += 1
            headers = {
                k: v
                for k, v in response.headers.items()
                if k
                in {
                    "content-type",
                    "content-language",
                    "content-security-policy",
                    "x-content-type-options",
                    "referrer-policy",
                    "permissions-policy",
                }
            }
            await route.fulfill(
                status=response.status, headers=headers, body=await response.body()
            )
        except (Error, ValueError, Unavailable):
            self.blocked = True
            try:
                await route.abort("blockedbyclient")
            except Error:
                pass

    async def _forward(self, route: Route, request, parts):
        """Full catalogue: keep cookies and methods, follow same-origin redirects here, never leave the origin.

        The browser runs behind a closed proxy, so a redirect handed back to Chromium would be fetched through
        that proxy and fail. Redirects are therefore followed in the route and the final response is served.
        """
        def loopback(url: str) -> str:
            bits = urlsplit(url)
            return bits._replace(netloc=f"127.0.0.1:{bits.port or 80}").geturl() if bits.hostname == "localhost" else url

        headers = {**await request.all_headers(), "host": parts.netloc}
        response = await route.fetch(url=loopback(request.url), max_redirects=0, timeout=10000, headers=headers)
        current = request.url
        for _ in range(5):
            if not 300 <= response.status < 400:
                break
            self.responses.append((request.method, urlsplit(current).path, response.status))
            location = response.headers.get("location", "")
            target = urljoin(current, location)
            try:
                same = bool(location) and local_origin(target) == self.origin
            except ValueError:
                same = False
            if not same:
                host = urlsplit(target).hostname or "another site"
                self.redirects[parts.path] = "external:" + host
                self.external.add(host)
                if request.resource_type != "document":
                    raise Unavailable()
                await route.fulfill(status=200, content_type="text/html", body=(
                    "<!doctype html><title>Redirected away</title><p>PitStop stopped a redirect to "
                    f"{html.escape(host)}. It only inspects the local app.</p>"))
                return
            current = target
            self.redirects[parts.path] = urlsplit(target).path
            get_headers = {k: v for k, v in headers.items() if not k.startswith("content-")}
            get_headers["host"] = urlsplit(target).netloc
            response = await route.fetch(url=loopback(target), method="GET", post_data="", max_redirects=0,
                                         timeout=10000, headers=get_headers)
        else:
            raise Unavailable()
        if request.resource_type != "document" and response.status >= 400 and response.status not in (401, 403, 404):
            self.network_errors += 1
        if request.resource_type == "script":
            self.scripts.append(parts.path)
            self.script_bytes += len(await response.body())
        self.responses.append((request.method, urlsplit(current).path, response.status))
        await route.fulfill(response=response)

    def console(self, message):
        if message.type == "error" and not DEV_NOISE.search(message.text):
            self.console_errors += 1
            if len(self.errors) < 8:
                self.errors.append(message.text[:300])


@asynccontextmanager
async def session(browser: Browser, suite: Suite, width: int = 1440):
    context = await browser.new_context(
        viewport={"width": width, "height": 812},
        locale="en-US",
        timezone_id="UTC",
        service_workers="block",
        accept_downloads=False,
        reduced_motion="reduce",
    )
    try:
        scope = Scope(suite)
        await context.route("**/*", scope.route)

        async def close_socket(socket):
            # Development servers open same-origin hot-reload sockets; refusing them is harmless.
            same = False
            try:
                same = local_origin(socket.url.replace("ws://", "http://", 1)) == scope.origin
            except ValueError:
                pass
            if not (scope.full and same):
                scope.blocked = True
            await socket.close()

        await context.route_web_socket("**/*", close_socket)
        page = await context.new_page()
        page.set_default_timeout(ACTION_TIMEOUT)
        page.on("console", scope.console)
        page.on(
            "requestfailed",
            lambda _: setattr(scope, "network_errors", scope.network_errors + 1),
        )
        def page_error(error):
            scope.console_errors += 1
            if len(scope.errors) < 8:
                scope.errors.append(("Uncaught " + str(error))[:300])

        page.on("pageerror", page_error)
        yield page, scope
    finally:
        await context.close()


async def open_entry(page: Page, suite: Suite) -> int:
    response = await page.goto(suite.url, wait_until="load", timeout=7000)
    if response is None or local_origin(page.url) != local_origin(suite.url):
        raise Unavailable()
    if "text/html" not in response.headers.get("content-type", ""):
        raise Unavailable()
    return response.status


PAGE_FACTS = r"""() => {
  const forms = [...document.forms].slice(0, 8).map((f, index) => ({
    index, method: (f.getAttribute('method') || 'get').toLowerCase(),
    action: new URL(f.getAttribute('action') || location.href, location.href).pathname,
    password: !!f.querySelector('input[type=password]'),
    file: !!f.querySelector('input[type=file]'),
    token: [...f.querySelectorAll('input[type=hidden]')].some(i => /csrf|xsrf|token|authenticity/i.test(i.name)),
    fields: [...f.elements].filter(e => ['INPUT','TEXTAREA','SELECT'].includes(e.tagName) && e.type !== 'hidden').length,
  }));
  const html = document.documentElement.outerHTML;
  const dev = /\/@vite\/client/.test(html) ? 'vite' : /_next\/static\/(development|webpack)|"buildId":"development"/.test(html) ? 'next'
    : /webpack-dev-server|react-refresh|__webpack_require__\.hmr/.test(html) ? 'webpack' : null;
  return {forms, dev, title: document.title,
          viewport_meta: !!document.querySelector('meta[name=viewport]')};
}"""


async def page_facts(page: Page) -> dict:
    return await page.evaluate(PAGE_FACTS)


async def observed_links(page: Page, approved_paths: set[str] | None) -> dict:
    return await page.evaluate("""paths => {
          const links = document.links, limit = Math.min(links.length, 64);
          const destinations = new Set();
          let outsidePlan = 0;
          for (let i = 0; i < limit; i++) {
            const link = links[i];
            if (link.origin === location.origin && !link.search && !link.hash && (paths === null || paths.includes(link.pathname)))
              destinations.add(link.pathname);
            else outsidePlan++;
          }
          return {entry:location.pathname, linked_paths:[...destinations].sort(),
                  inspected_links:limit, outside_plan:outsidePlan, omitted_links:links.length-limit};
        }""", None if approved_paths is None else sorted(approved_paths))


async def discovery(browser: Browser, suite: Suite) -> dict:
    async with session(browser, suite) as (page, scope):
        status = await open_entry(page, suite)
        approved = None if scope.full else scope.documents
        if scope.full:
            await settle(page)
        # Traverse only observed destinations in the configured journey scope
        # (full catalogue: any same-origin page, bounded below).
        entry = await observed_links(page, approved)
        facts = {entry["entry"]: {**await page_facts(page), "api": sorted(set(scope.api_calls))}}
        summary = {
            "entry_graph": entry,
            "status": status,
            "load_ms": await page.evaluate(
                "() => Math.round(performance.getEntriesByType('navigation')[0]?.loadEventEnd || 0)"
            ),
            "buttons": await page.get_by_role("button").count(),
            "links": await page.get_by_role("link").count(),
            "forms": await page.locator("form").count(),
            "restricted": scope.blocked,
        }

        pages = [entry]
        pending = list(entry["linked_paths"])
        attempted = {entry["entry"]}
        unavailable = []
        while pending and len(pages) < (10 if scope.full else 64):
            path = pending.pop(0)
            if path in attempted:
                continue
            attempted.add(path)
            before = len(scope.api_calls)
            try:
                response = await page.goto(local_origin(suite.url) + path, wait_until="load", timeout=7000)
                if (not response or not response.ok or urlsplit(page.url).path != path
                        or scope.redirects.get(path, path) != path
                        or "text/html" not in response.headers.get("content-type", "")):
                    raise Unavailable()
                if scope.full:
                    await settle(page)
                node = await observed_links(page, approved)
                facts[path] = {**await page_facts(page), "api": sorted(set(scope.api_calls[before:]))}
            except (Error, Unavailable):
                unavailable.append(path)
                continue
            pages.append(node)
            pending.extend(node["linked_paths"])
        summary["page_graph"] = {
            "pages": pages, "unavailable": unavailable,
            "unreached": sorted(scope.documents - attempted),
        }
        summary["restricted"] = scope.blocked
        if scope.full:
            summary["pages"] = facts
            summary["dev_server"] = next((f["dev"] for f in facts.values() if f["dev"]), None)
            summary["scripts"] = sorted(set(scope.scripts))[:40]
            summary["external_hosts"] = sorted(h for h in scope.external if h)[:20]
            summary["api_calls"] = sorted(set(scope.api_calls))[:20]
        return summary


async def settle(page: Page, timeout: int = 2500):
    """Let client-rendered apps finish their first data requests."""
    try:
        await page.wait_for_load_state("networkidle", timeout=timeout)
    except Error:
        pass


async def evaluate_check(
    page: Page, suite: Suite, check: Check, status: int, ctx: dict | None = None
) -> Observation:
    def compare(ok: bool, actual: str, signature: str) -> Observation:
        return Observation(
            status="passed" if ok else "failed",
            actual=actual,
            signature=None if ok else signature,
        )

    if check.category:
        from .catalogue import evaluate
        return await evaluate(page, suite, check, status, ctx or {})
    if check.id == "document":
        return compare(
            200 <= status < 300,
            f"Entry document returned HTTP {status}.",
            f"http-{status}",
        )
    if not 200 <= status < 300:
        raise Unavailable()
    if check.id == "subtotal-v1":
        from .oracle import observe_product
        assert suite.product_oracle is not None
        return await observe_product(page, suite.product_oracle)
    if check.id.startswith("oracle-"):
        from .dsl import Blocked, run_oracle
        spec = next(o for o in [*suite.oracles, *suite.proposed] if f"oracle-{o.id}" == check.id)
        try:
            ok, actual, signature = await run_oracle(page, spec, local_origin(suite.url), suite.tier >= 2)
        except Blocked as reason:
            return Observation(status="blocked", actual=f"Oracle prerequisite unavailable: {reason}.")
        return Observation(status="passed" if ok else "failed", actual=actual, signature=signature)
    if check.id.startswith("layout-"):
        width, content = await page.evaluate(
            "() => [innerWidth, document.documentElement.scrollWidth]"
        )
        return compare(
            content <= width + 1,
            f"Viewport {width}px; document {content}px.",
            f"overflow-{width}-{content}",
        )
    if check.id == "image-alt":
        if not AXE.is_file():
            raise Unavailable()
        await page.add_script_tag(path=str(AXE))
        result = await page.evaluate("""async () => {
          const {violations, passes, incomplete} = await axe.run(document, {
            runOnly: ['image-alt'], iframes: false
          });
          const targets = violations.flatMap(v => v.nodes.map(n => JSON.stringify(n.target))).sort();
          return {targets, applicable: passes.length + violations.length, incomplete: incomplete.length};
        }""")
        if result["targets"]:
            import hashlib

            fingerprint = hashlib.sha256(
                "\n".join(result["targets"]).encode()
            ).hexdigest()[:16]
            return compare(
                False,
                f"{len(result['targets'])} image(s) failed axe image-alt.",
                f"image-alt-{fingerprint}",
            )
        if result["incomplete"] or not result["applicable"]:
            return Observation(
                status="inconclusive", actual="No conclusive applicable axe result."
            )
        return compare(True, "Applicable images passed axe image-alt.", "")
    if check.id == "action":
        assert suite.action is not None
        control = page.get_by_role("button", name=suite.action.button, exact=True)
        if (
            await control.count() != 1
            or not await control.is_visible()
            or not await control.is_enabled()
        ):
            raise Unavailable()
        if not await control.evaluate(
            "e => e.tagName === 'BUTTON' && e.type === 'button' && !e.form"
        ):
            raise Unavailable()
        heading = page.get_by_role("heading", name=suite.action.heading, exact=True)
        if await heading.count():
            raise Unavailable()  # Outcome must be attributable to the click.
        await control.click()
    else:
        journey = suite.journeys[int(check.id.split("-")[1])]
        link = page.get_by_role("link", name=journey.link, exact=True)
        if await link.count() != 1 or not await link.is_visible():
            raise Unavailable()
        href = urlsplit(urljoin(page.url, await link.get_attribute("href") or ""))
        if (
            local_origin(href.geturl()) != local_origin(suite.url)
            or href.path != journey.path
            or href.query
            or await link.get_attribute("target") not in (None, "", "_self")
            or await link.get_attribute("download") is not None
        ):
            raise Unavailable()
        await link.click()
        heading = page.get_by_role("heading", name=journey.heading, exact=True)
    try:
        await expect(heading).to_be_visible(timeout=ACTION_TIMEOUT)
    except AssertionError:
        return compare(
            False,
            "The declared heading did not become visible within 2 seconds.",
            "missing-expected-heading",
        )
    if check.id.startswith("journey-") and urlsplit(page.url).path != journey.path:
        return compare(
            False,
            "The final path differed from the declared destination.",
            "wrong-path",
        )
    return compare(
        True,
        "The declared destination and heading matched."
        if check.owner == "scout"
        else "The declared heading appeared after the click.",
        "",
    )


async def observe(
    browser: Browser, suite: Suite, check: Check, directory: Path, attempt: int, ctx: dict | None = None
):
    start = monotonic()
    width = 375 if check.id == "layout-375" else 1440
    async with session(browser, suite, width) as (page, scope):
        ctx = {**(ctx or {}), "scope": scope}
        try:
            status = await open_entry(page, suite)
            result = await evaluate_check(page, suite, check, status, ctx)
        except (Unavailable, BrowserTimeout, ValueError):
            result = Observation(
                status="blocked",
                actual="Entry, control or scope prerequisites were unavailable.",
            )
        except Error:
            result = Observation(
                status="inconclusive",
                actual="The browser could not finish this observation.",
            )
        if scope.blocked or (scope.network_errors and check.id != "document" and not scope.full):
            result = Observation(
                status="blocked",
                actual="A required resource was restricted or unavailable.",
            )
        if suite.screenshots and (result.status == "failed" or attempt == 2):
            name = f"{check.id}-{attempt}.png"
            try:
                await page.screenshot(
                    path=directory / name,
                    timeout=2500,
                    animations="disabled",
                    mask=[
                        page.locator(
                            "input,textarea,[contenteditable],[data-private],iframe"
                        )
                    ],
                )
                result.screenshot = name
            except Error:
                pass  # The measured assertion remains available as evidence.
        result.requests = scope.requests
        result.console_errors = scope.console_errors
        result.network_errors = scope.network_errors
        result.duration_ms = round((monotonic() - start) * 1000)
        return result
