"""Bounded browser observations for an explicitly approved local development origin."""

from __future__ import annotations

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


class Scope:
    def __init__(self, suite: Suite):
        self.origin = local_origin(suite.url)
        self.documents = {
            urlsplit(suite.url).path or "/",
            *(j.path for j in suite.journeys),
            *(path for o in suite.oracles for path in o.paths),
        }
        self.requests = self.console_errors = self.network_errors = 0
        self.blocked = False

    async def route(self, route: Route):
        request = route.request
        self.requests += 1
        try:
            parts = urlsplit(request.url)
            permitted = (
                local_origin(request.url) == self.origin
                and request.method == "GET"
                and self.requests <= 40
                and request.resource_type
                in {"document", "script", "stylesheet", "image", "font"}
                and (
                    request.resource_type != "document"
                    or (parts.path in self.documents and not parts.query)
                )
            )
            if not permitted:
                raise Unavailable()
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
            await route.abort("blockedbyclient")

    def console(self, message):
        self.console_errors += int(message.type == "error")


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
        page.on(
            "pageerror",
            lambda _: setattr(scope, "console_errors", scope.console_errors + 1),
        )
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


async def observed_links(page: Page, approved_paths: set[str]) -> dict:
    return await page.evaluate("""paths => {
          const links = document.links, limit = Math.min(links.length, 64);
          const destinations = new Set();
          let outsidePlan = 0;
          for (let i = 0; i < limit; i++) {
            const link = links[i];
            if (link.origin === location.origin && !link.search && !link.hash && paths.includes(link.pathname))
              destinations.add(link.pathname);
            else outsidePlan++;
          }
          return {entry:location.pathname, linked_paths:[...destinations].sort(),
                  inspected_links:limit, outside_plan:outsidePlan, omitted_links:links.length-limit};
        }""", sorted(approved_paths))


async def discovery(browser: Browser, suite: Suite) -> dict:
    async with session(browser, suite) as (page, scope):
        status = await open_entry(page, suite)
        # Traverse only observed destinations in the configured journey scope.
        entry = await observed_links(page, scope.documents)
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
        while pending:
            path = pending.pop(0)
            if path in attempted:
                continue
            attempted.add(path)
            try:
                response = await page.goto(local_origin(suite.url) + path, wait_until="load", timeout=7000)
                if (not response or not response.ok or urlsplit(page.url).path != path
                        or "text/html" not in response.headers.get("content-type", "")):
                    raise Unavailable()
                node = await observed_links(page, scope.documents)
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
        return summary


async def evaluate_check(
    page: Page, suite: Suite, check: Check, status: int
) -> Observation:
    def compare(ok: bool, actual: str, signature: str) -> Observation:
        return Observation(
            status="passed" if ok else "failed",
            actual=actual,
            signature=None if ok else signature,
        )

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
        spec = next(o for o in suite.oracles if f"oracle-{o.id}" == check.id)
        try:
            ok, actual, signature = await run_oracle(page, spec, local_origin(suite.url))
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
    browser: Browser, suite: Suite, check: Check, directory: Path, attempt: int
):
    start = monotonic()
    width = 375 if check.id == "layout-375" else 1440
    async with session(browser, suite, width) as (page, scope):
        try:
            status = await open_entry(page, suite)
            result = await evaluate_check(page, suite, check, status)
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
        if scope.blocked or (scope.network_errors and check.id != "document"):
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
