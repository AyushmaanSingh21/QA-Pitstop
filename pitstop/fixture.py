"""Small disposable storefront. Both variants exercise the same inspection plan."""

import html
import sqlite3
import subprocess
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.responses import HTMLResponse, JSONResponse, PlainTextResponse, RedirectResponse, Response

# Fake credentials are assembled at runtime so no key-shaped literal is committed.
FAKE_OPENAI = "sk-" + "proj-" + "PitStopFixtureNotARealKey" + "0123456789abcdef"
FAKE_STRIPE = "sk_" + "live_" + "PitStopFixture" + "0000000000"
PRODUCTS = [("Canvas tote", "24.50"), ("Field notebook", "9.00"), ("Enamel mug", "14.00")]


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

    vibe_app(app)
    return app


def vibe_app(app: FastAPI):
    """Vibe Shop: a seeded app for the full check-up. /vibe/broken/ has one defect per catalogue row."""
    attempts = {"broken": 0, "corrected": 0}

    def secure(response: Response, variant: str) -> Response:
        if variant == "corrected":
            response.headers.update({
                "Content-Security-Policy": "default-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:",
                "X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY",
                "Referrer-Policy": "strict-origin-when-cross-origin"})
        return response

    def page(variant: str, title: str, body: str, status: int = 200, cookie: bool = False) -> Response:
        base = f"/vibe/{variant}/"
        broken = variant == "broken"
        grid = "grid-template-columns:repeat(3,160px);min-width:520px" if broken else \
            "grid-template-columns:repeat(auto-fit,minmax(140px,1fr))"
        document = f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
        <meta name="viewport" content="width=device-width,initial-scale=1"><title>{title} · Vibe Shop</title>
        <style>body{{font:17px system-ui;margin:0;background:#fff;color:#1d2420}}header,main{{padding:16px}}
        nav a{{margin-right:12px;color:#0b4f9c}}.grid{{display:grid;gap:12px;{grid}}}
        .card{{border:1px solid #888;padding:8px}}</style></head><body>
        <header><h1>Vibe Shop</h1><nav><a href="{base}">Home</a><a href="{base}search">Search</a>
        <a href="{base}login">Log in</a><a href="{base}admin">Admin</a></nav></header><main>{body}</main></body></html>"""
        response = HTMLResponse(document, status_code=status)
        if cookie:
            response.headers["set-cookie"] = ("session=guest-123; Path=/" if broken
                                              else "session=guest-123; HttpOnly; SameSite=Lax; Path=/")
        return secure(response, variant)

    def known(variant: str):
        return variant in ("broken", "corrected")

    @app.get("/vibe/{variant}/")
    def home(variant: str):
        if not known(variant):
            return HTMLResponse("Missing fixture", status_code=404)
        base = f"/vibe/{variant}/"
        if variant == "broken":
            extra = ('<button class="icon"><svg aria-hidden="true" width="16" height="16"><circle cx="8" cy="8" '
                     f'r="6"/></svg></button><script>window.AI_KEY = "{FAKE_OPENAI}";</script>')
        else:
            extra = '<button aria-label="Open cart"><svg aria-hidden="true" width="16" height="16"><circle cx="8" ' \
                    'cy="8" r="6"/></svg></button>'
        return page(variant, "Home", f'<h2>Products</h2><div id="products" class="grid"></div>{extra}'
                    f'<script src="{base}app.js"></script>', cookie=True)

    @app.get("/vibe/{variant}/app.js")
    def script(variant: str):
        if not known(variant):
            return PlainTextResponse("", status_code=404)
        base = f"/vibe/{variant}/"
        if variant == "broken":
            code = (f"const list = document.getElementById('products');\n"
                    f"fetch('{base}api/products').then(r => r.json()).then(items => {{ list.innerHTML = items.map(i => "
                    "'<div class=card><h3>' + i.name + '</h3><p>$' + i.price + '</p></div>').join('') });\n"
                    "window.analytics.track('page_view');\n//# sourceMappingURL=app.js.map\n")
        else:
            code = (f"const list = document.getElementById('products');\n"
                    "list.setAttribute('aria-busy', 'true'); list.textContent = 'Loading products…';\n"
                    f"fetch('{base}api/products').then(r => {{ if (!r.ok) throw new Error('HTTP ' + r.status); return r.json() }})\n"
                    ".then(items => { list.textContent = ''; for (const i of items) { const card = document.createElement('div');"
                    " card.className = 'card'; const h = document.createElement('h3'); h.textContent = i.name;"
                    " const p = document.createElement('p'); p.textContent = '$' + i.price; card.append(h, p);"
                    " list.append(card) } })\n"
                    ".catch(() => { list.textContent = \"We couldn't load products. Please try again.\" })\n"
                    ".finally(() => list.removeAttribute('aria-busy'));\n")
        return secure(Response(code, media_type="application/javascript"), variant)

    @app.get("/vibe/{variant}/app.js.map")
    def source_map(variant: str):
        if variant != "broken":
            return PlainTextResponse("Not found", status_code=404)
        return JSONResponse({"version": 3, "sources": ["app.ts"], "names": [], "mappings": "AAAA"})

    @app.get("/vibe/{variant}/.env")
    def env_file(variant: str):
        if variant != "broken":
            return PlainTextResponse("Not found", status_code=404)
        return PlainTextResponse(f"OPENAI_API_KEY={FAKE_OPENAI}\nDATABASE_URL=postgres://app:pw@db/app\n")

    @app.api_route("/vibe/{variant}/api/products", methods=["GET", "OPTIONS"])
    def products(variant: str, request: Request):
        response = JSONResponse([{"name": n, "price": p} for n, p in PRODUCTS])
        origin = request.headers.get("origin")
        if variant == "broken" and origin:
            response.headers.update({"Access-Control-Allow-Origin": origin,
                                     "Access-Control-Allow-Credentials": "true"})
        return secure(response, variant)

    @app.get("/vibe/{variant}/search")
    def search(variant: str, q: str = ""):
        if not known(variant):
            return HTMLResponse("Missing fixture", status_code=404)
        broken = variant == "broken"
        db = sqlite3.connect(":memory:")
        db.execute("create table products (name text, price text)")
        db.executemany("insert into products values (?, ?)", PRODUCTS)
        results = ""
        if q:
            try:
                rows = (db.execute(f"select name from products where name like '%{q}%'") if broken
                        else db.execute("select name from products where name like ?", (f"%{q}%",))).fetchall()
            except sqlite3.Error as error:
                return page(variant, "Error", f"<h2>Server error</h2><pre>sqlite3.OperationalError: {error}</pre>", 500)
            shown = q if broken else html.escape(q)
            results = f"<p>Results for {shown}</p><ul>" + "".join(f"<li>{html.escape(r[0])}</li>" for r in rows) + "</ul>"
        field = ('<input name="q" type="search">' if broken else
                 '<label for="q">Search products</label> <input id="q" name="q" type="search">')
        return page(variant, "Search", f'<h2>Search</h2><form method="get" action="/vibe/{variant}/search">{field}'
                    f'<button type="submit">Search</button></form>{results}')

    def login_form(variant: str, message: str = "") -> str:
        token = '<input type="hidden" name="csrf_token" value="fixture-token">' if variant == "corrected" else ""
        return (f'<h2>Log in</h2>{message}<form method="post" action="/vibe/{variant}/login">{token}'
                '<label for="email">Email</label> <input id="email" name="email" type="email"> '
                '<label for="password">Password</label> <input id="password" name="password" type="password"> '
                '<button type="submit">Log in</button></form>')

    @app.get("/vibe/{variant}/login")
    def login(variant: str):
        if not known(variant):
            return HTMLResponse("Missing fixture", status_code=404)
        return page(variant, "Log in", login_form(variant), cookie=True)

    @app.post("/vibe/{variant}/login")
    async def attempt(variant: str, request: Request):
        await request.body()
        if not known(variant):
            return HTMLResponse("Missing fixture", status_code=404)
        attempts[variant] += 1
        if variant == "corrected" and attempts[variant] > 5:
            return page(variant, "Slow down", "<h2>Too many attempts</h2><p>Please wait a minute.</p>", 429)
        return page(variant, "Log in", login_form(variant, "<p>Invalid email or password.</p>"), 401)

    @app.get("/vibe/{variant}/admin")
    def admin(variant: str):
        if variant == "corrected":
            return RedirectResponse("/vibe/corrected/login", status_code=302)
        if variant != "broken":
            return HTMLResponse("Missing fixture", status_code=404)
        return page(variant, "Admin", "<h2>Admin panel</h2><p>All orders: #1001 Canvas tote, #1002 Enamel mug.</p>")


def write_vibe_project(root: Path, broken: bool) -> Path:
    """Write a small Next.js-style project with real git history for the static scanner."""
    files = {
        "package.json": '{"name":"vibe-shop","dependencies":{"next":"15.0.0","react":"19.0.0",'
                        '"@supabase/supabase-js":"2.45.0","stripe":"16.0.0"'
                        + ('' if broken else ',"@sentry/nextjs":"8.0.0","@upstash/ratelimit":"2.0.0"') + '}}',
        "src/lib/ai.ts": ("import OpenAI from 'openai'\nexport const client = new OpenAI({ apiKey: "
                          + (f'"{FAKE_OPENAI}"' if broken else "process.env.OPENAI_API_KEY") + " })\n"),
        "supabase/migrations/001_init.sql": "create table public.notes (id uuid primary key, user_id uuid, body text);\n"
            "create table public.profiles (id uuid primary key);\n"
            "alter table public.profiles enable row level security;\n"
            + ("" if broken else "alter table public.notes enable row level security;\n"),
        "app/api/stripe/webhook/route.ts": (
            "export async function POST(req: Request) {\n  const event = await req.json()\n"
            "  if (event.type === 'checkout.session.completed') { /* mark paid */ }\n  return Response.json({})\n}\n"
            if broken else
            "import Stripe from 'stripe'\nconst stripe = new Stripe(process.env.STRIPE_SECRET_KEY!)\n"
            "export async function POST(req: Request) {\n  const body = await req.text()\n"
            "  const event = stripe.webhooks.constructEvent(body, req.headers.get('stripe-signature')!, "
            "process.env.STRIPE_WEBHOOK_SECRET!)\n  return Response.json({ received: event.id })\n}\n"),
        "app/admin/page.tsx": ("export default function Admin({ note }) {\n  return <div dangerouslySetInnerHTML={{ "
                               "__html: note.body }} />\n}\n" if broken else
                               "import DOMPurify from 'isomorphic-dompurify'\nexport default function Admin({ note }) "
                               "{\n  return <div dangerouslySetInnerHTML={{ __html: DOMPurify.sanitize(note.body) }} "
                               "/>\n}\n"),
        "server/db.py": ('def order(cursor, order_id):\n    return cursor.execute(f"SELECT * FROM orders WHERE id = '
                         '{order_id}")\n' if broken else
                         'def order(cursor, order_id):\n    return cursor.execute("SELECT * FROM orders WHERE id = ?", '
                         '(order_id,))\n'),
        "next.config.js": "module.exports = { productionBrowserSourceMaps: " + ("true" if broken else "false") + " }\n",
        ".env": f"OPENAI_API_KEY={FAKE_OPENAI}\n" + ("NEXT_PUBLIC_SUPABASE_SERVICE_ROLE_KEY=placeholder\n" if broken else ""),
    }
    if not broken:
        files[".gitignore"] = ".env*\n!.env.example\nnode_modules\n"
        files[".env.example"] = "OPENAI_API_KEY=your-key-here\n"
    root.mkdir(parents=True, exist_ok=True)

    def git(*args):
        subprocess.run(["git", "-c", "user.name=PitStop Fixture", "-c", "user.email=fixture@example.invalid",
                        "-c", "commit.gpgsign=false", *args], cwd=root, check=True, capture_output=True)

    git("init", "-q")
    if broken:
        (root / "scripts").mkdir(exist_ok=True)
        (root / "scripts/seed.js").write_text(f"const stripe = require('stripe')('{FAKE_STRIPE}')\n", encoding="utf8")
        git("add", "-A")
        git("commit", "-q", "-m", "seed script")
        (root / "scripts/seed.js").unlink()
    for rel, content in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(content, encoding="utf8")
    git("add", "-A")
    git("commit", "-q", "-m", "app")
    return root
