"""Small disposable storefront. Both variants exercise the same inspection plan."""

from fastapi import FastAPI
from fastapi.responses import HTMLResponse


def fixture_app() -> FastAPI:
    app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)

    @app.get("/{variant}/", response_class=HTMLResponse)
    def storefront(variant: str):
        if variant not in {"broken", "corrected"}:
            return HTMLResponse("Missing fixture", status_code=404)
        broken = variant == "broken"
        width = "min-width:430px;" if broken else "max-width:100%;"
        alt = "" if broken else 'alt="Blue canvas tote"'
        action = "" if broken else "document.querySelector('#delivery').hidden = false"
        return f"""<!doctype html><html lang="en"><meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1"><title>Field Goods</title>
        <style>body{{font:18px system-ui;margin:24px;background:#f7f4eb;color:#26372d}}
        main{{{width}}}button,a{{margin:8px;padding:8px}}img{{width:70px}}</style>
        <main><h1>Field Goods</h1><h2>Canvas tote</h2>
        <img {alt} src="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='60' height='60'%3E%3Crect width='60' height='60' fill='teal'/%3E%3C/svg%3E">
        <button type="button" onclick="{action}">Show delivery options</button>
        <h2 id="delivery" hidden>Delivery options</h2>
        <nav><a href="/shipping">Shipping guide</a><a href="/orders">Recent orders</a></nav></main></html>"""

    @app.get("/cart/{variant}/", response_class=HTMLResponse)
    def cart(variant: str):
        """Executable-oracle demo: the broken cart forgets to update its subtotal."""
        if variant not in {"broken", "corrected"}:
            return HTMLResponse("Missing fixture", status_code=404)
        total = "price * qty" if variant == "corrected" else "price"
        return f"""<!doctype html><html lang="en"><meta charset="utf-8"><title>Field Goods cart</title>
        <style>body{{font:18px system-ui;margin:24px;background:#f7f4eb;color:#26372d}}</style>
        <main><h1>Your cart</h1><p>Canvas tote <span data-testid="price">$24.50</span></p>
        <p>Quantity <span data-testid="qty">1</span>
        <button type="button" data-testid="increase">Add one</button></p>
        <p>Subtotal <strong data-testid="subtotal">$24.50</strong></p></main>
        <script>let qty = 1; const price = 24.5;
        document.querySelector('[data-testid=increase]').addEventListener('click', () => {{
          qty += 1; document.querySelector('[data-testid=qty]').textContent = qty;
          document.querySelector('[data-testid=subtotal]').textContent = '$' + ({total}).toFixed(2);
        }});</script></html>"""

    @app.get("/shipping", response_class=HTMLResponse)
    def shipping():
        return "<html lang='en'><title>Shipping</title><main><h1>Shipping guide</h1></main></html>"

    @app.get("/orders", response_class=HTMLResponse)
    def orders():
        return "<html lang='en'><title>Orders</title><main><h1>Recent orders</h1></main></html>"

    return app
