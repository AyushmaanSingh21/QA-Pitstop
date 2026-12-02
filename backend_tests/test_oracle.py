import asyncio
from playwright.async_api import async_playwright

from pitstop.contracts import ProductOracle
from pitstop.oracle import observe_product


def test_product_oracle_replay_clean_and_ambiguous_controls():
    rule = ProductOracle(version=1, requirement="Display line subtotal before tax",
                         unit_price="price", quantity="qty", subtotal="total")
    async def run():
        async with async_playwright() as driver:
            browser = await driver.chromium.launch()
            observed = []
            for total in ("0.25", "0.25", "0.30", "invalid"):
                context = await browser.new_context()
                page = await context.new_page()
                await page.set_content(f'<span data-testid="price">0.10</span><span data-testid="qty">3</span><span data-testid="total">{total}</span>')
                observed.append(await observe_product(page, rule))
                await context.close()
            assert [o.status for o in observed] == ["failed","failed","passed","blocked"]
            assert observed[0].signature == observed[1].signature
            await browser.close()
    asyncio.run(run())
