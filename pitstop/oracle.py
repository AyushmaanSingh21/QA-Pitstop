"""Version-one decimal product oracle for an operator-declared business rule."""
import re
from decimal import Decimal, localcontext

from playwright.async_api import Page

from .contracts import Observation, ProductOracle


async def observe_product(page: Page, rule: ProductOracle) -> Observation:
    # Read all operands in one browser task so a rerender cannot mix revisions.
    values = await page.evaluate("""ids => ids.map(id => {
        const matches = document.querySelectorAll('[data-testid="' + CSS.escape(id) + '"]');
        if (matches.length !== 1 || !matches[0].checkVisibility({visibilityProperty:true, opacityProperty:true})) return null;
        return matches[0].innerText?.trim() ?? null;
    })""", [rule.unit_price, rule.quantity, rule.subtotal])
    if any(not isinstance(v, str) or not re.fullmatch(r"-?[0-9]{1,14}(?:\.[0-9]{1,6})?", v) for v in values):
        return Observation(status="blocked", actual="Required visible decimal operands were missing, ambiguous or unreadable.")
    price, quantity, subtotal = map(Decimal, values)
    with localcontext() as ctx:
        ctx.prec = 42
        expected = price * quantity
    actual = f"Unit price {price} × quantity {quantity} = {expected}; displayed subtotal {subtotal}."
    return Observation(status="passed" if expected == subtotal else "failed", actual=actual,
                       signature=None if expected == subtotal else f"product-v1:{price}:{quantity}:{subtotal}")
