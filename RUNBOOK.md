# PitStop QA developer runbook

A website QA service station with an interactive pixel-art garage. The standalone frontend offers a scripted demo. The local Python runner uses Chromium to inspect an explicitly approved development site, records measurements and optionally captures screenshots, and repeats failed assertions in a fresh context.

## Interface and artwork

The interface follows the workshop design system in [DESIGN.md](DESIGN.md): white surfaces, racing-red actions, and a framed pixel-art room. Product context for design work is in [PRODUCT.md](PRODUCT.md).

Runtime art is generated from the supplied asset pack in `public/assets/assets`:

```sh
# Crew portraits, mechanic frame strips, cars and painted rooms -> public/art/v2
uv run --system-certs --no-project --with pillow --with numpy --with scipy python scripts/cut-art.py
# Walk grids and anchors for each painted room -> public/art/floors/*.tmj
python scripts/draw-rooms.py
```

To change where the crew can walk or stand, edit the blocked rectangles and anchors in `scripts/draw-rooms.py` and rerun it. `npm test` checks that every mechanic can still reach its station.

## Run a real local inspection

For the Windows x64 desktop candidate, see the [installer build, smoke test and signing notes](desktop/README.md). The [Windows desktop workflow](https://github.com/AyushmaanSingh21/QA-Pitstop/actions/workflows/windows-desktop.yml) packages the garage, Python runner and browser together.

Install Python 3.12, uv, Node.js 22.12+ or 24, and npm. From the repository root, prepare the garage and the pinned browser:

```sh
npm ci
npm run build
uv sync --locked
uv run python -m playwright install chromium --only-shell
```

In one terminal, run the sample storefront:

```sh
uv run python -m pitstop fixture
```

In another, start the authenticated local garage:

```sh
uv run python -m pitstop serve --suite fixtures/storefront.json --authorize-origin http://127.0.0.1:8766
```

Open the printed `/local` URL and enter the pairing token from the runner terminal. Start the supplied inspection. Rerun with the entry path changed from `/broken/` to `/corrected/` to compare results. Select a finding to inspect the initial and replay observations. The default suite contains seven checks and two shopper journeys.

For a terminal-only JSON report, use `inspect` in place of `serve`. One process owns each data directory. To inspect another local site, copy the suite, change the URL and expected outcomes, and pass its exact HTTP loopback origin. The control API and target must run on different ports. The suite can omit the button assertion and journeys for a document, layout and accessibility-only inspection.

### Scope, evidence and planning

For a baseline scan without a suite file:

```sh
uv run python -m pitstop inspect --url http://localhost:5173/ --authorize-origin http://localhost:5173
```

- Wrench checks the entry response and an explicitly named in-page button against an expected heading. Polish measures document width at 1440px and 375px and runs the pinned axe-core image-alt rule. Scout follows up to two named links to declared destinations. Each observation starts with a fresh context.
- The runner permits bounded same-origin GET requests and declared navigation paths. Authenticated flows, redirects, third-party dependencies, form submissions and network-dependent actions may be blocked. The report distinguishes blocked, inconclusive and untested checks from confirmed defects. The protocol supports HTTP loopback targets for this increment.
- SQLite retains the ordered log and suite in `.pitstop/`. Private screenshot files sit under the job ID. Screenshots are opt-in and mask form fields, editable elements, frames and `[data-private]` regions. Other visible content can appear in screenshots. Console and network evidence records counts. The local API requires a runner token. The garage holds it in tab memory and reconnects by event sequence.
- Deterministic planning runs without an API key. To enable hosted prioritization, set `OPENAI_API_KEY` and `PITSTOP_MODEL` in your environment, then run `uv run --extra ai python -m pitstop serve ... --ai` using the same suite and origin arguments. Foreman sends fixed check IDs and aggregate control counts in a single Responses API request. Tool results, page text, screenshots and credentials stay local. The SDK has a 512-token output limit and tracing is disabled. If prioritization fails, an event records the fallback to the declared plan.
- To run the backend tests, build the frontend, install Chromium, then run `uv run --locked python -m pytest -q -s`. This includes the integrated production garage against a real fixture server.

## Full check-up for AI-built apps

The full check-up adds about 40 checks drawn from the usual "before you deploy" lists. They cover leaked keys, served `.env` and `.git` files, source maps, security headers, CORS, cookies, CSRF, private pages, XSS and SQL injection probes, sign-in rate limits, API failures and loading states, console errors, mobile layout, full axe-core accessibility and load speed. Every browser finding is replayed in a fresh context before it is reported as confirmed. No model or key is needed for any of it.

```sh
uv run python -m pitstop serve --url http://localhost:5173/ --authorize-origin http://localhost:5173 --full --project ../my-app
```

- `--project` grants read-only access to your project folder. It enables code checks: keys in source and in the last 300 commits, committed `.env` files, browser-exposed `NEXT_PUBLIC_`/`VITE_` secrets, Supabase RLS and Firestore rules, unsigned webhooks, string-built SQL, raw-HTML rendering, debug flags, error monitoring and rate limiting. The folder can only be granted on the command line, never through the API.
- The permission level is chosen in the garage. Levels are 0 (observe), 1 (interact, the default), 2 (submit forms with test data) and 3 (also send injection markers and 12 rapid sign-in attempts). Use levels 2 and 3 only against local or staging data. Pages that must require sign-in can be listed so the access check gives a firm answer.
- To see every row fire, run `uv run python -m pitstop fixture` and inspect `http://127.0.0.1:8766/vibe/broken/` (one defect per check), then `/vibe/corrected/` (all clean).

### The report

The report opens with **Ready to deploy? Ready to ship / Not yet / Couldn't tell**. Failed checks are listed most serious first, each with what was seen, where, why it matters and how to fix it. Each finding also carries a confidence label: **Confirmed twice**, **Found in code**, **Seen once**, **Needs your review** or **Couldn't test**. A checklist covers what cannot be seen from localhost, such as HTTPS, spending caps, backups and dependency audits.

The report ends with a **prompt for your AI coding assistant**. Paste it into Claude Code, Cursor, Codex, Lovable or Bolt. It lists every problem in order, with evidence and the fix, and it contains no secret values (keys are always shown as `[REDACTED OpenAI API key sk-p… #fingerprint]`). Use **Copy prompt**, **Download prompt** or **Export Markdown**.

### AI crew: bring your own key

With a model key, the Crew Chief plans up to six exploration cards. Wrench, Scout, Polish and Locksmith then explore with Playwright: page snapshots, screenshots, clicks and typing within the permission level, plus code search when a project is granted. They can propose up to three extra checks each in the oracle DSL. **Models propose and the engine decides.** A proposal counts only after the engine runs it twice in fresh browser contexts. The Crew Chief also writes a plain-language summary, which is labelled and never changes a result.

```sh
set PITSTOP_PROVIDER=gemini
set PITSTOP_MODEL=gemini-2.5-flash
set GEMINI_API_KEY=your-key
uv run python -m pitstop crew-check
uv run python -m pitstop serve --url http://localhost:5173/ --authorize-origin http://localhost:5173 --crew --project ../my-app
```

| Provider | `PITSTOP_PROVIDER` | Key variable |
| --- | --- | --- |
| Google Gemini (recommended to start: free key from [AI Studio](https://aistudio.google.com/apikey)) | `gemini` | `GEMINI_API_KEY` |
| OpenAI | `openai` | `OPENAI_API_KEY` |
| Anthropic | `anthropic` | `ANTHROPIC_API_KEY` |
| OpenRouter | `openrouter` | `OPENROUTER_API_KEY` |
| Ollama (local, no key) | `ollama` | none |
| Any OpenAI-compatible server | `openai_compatible` plus `PITSTOP_BASE_URL` | `PITSTOP_API_KEY` |

`PITSTOP_API_KEY` overrides the provider-specific variable. `PITSTOP_CHIEF_MODEL` can give the Crew Chief a stronger model. `PITSTOP_VISION=0` stops screenshots being sent, and `PITSTOP_TOKEN_BUDGET` caps tokens per run (default 600,000). Consumer subscriptions such as ChatGPT Plus or Google AI Pro do not include API access; create an API key on the provider's developer console. The desktop app stores the key with Windows encryption and has a **Test connection** button.

What leaves your computer: page text and code excerpts with secrets redacted, screenshots (unless vision is off), and the check titles. The key goes only to the endpoint you configured. Everything else stays in `.pitstop/`.

## Run the standalone demo

![PitStop QA desktop sample with the crew sidebar, Old Garage floor and checkout evidence open](docs/verification/light-shell-evidence.png)

Use Node.js 22.12+ or Node.js 24 and npm.

```sh
npm ci
npm run dev
```

Open the local URL printed by Vite. The first visit opens a paused sample job midway through its inspection so the crew and evidence are available immediately. Select **Resume** to continue or **New service** to watch a fresh job from arrival to departure. Select the PitStop QA wordmark to visit the landing page.

## Try a complete inspection

1. Start a service, specify a target and objectives, and select the inspection crew.
2. Use the storefront with known issues to follow Wrench's checkout failure, Polish's responsive and accessibility findings, and Scout's two shopper journeys.
3. Inspect a finding to see its expected and observed behavior, reproduction steps and sample evidence.
4. Open the final report and copy or download the Markdown. Rerun with the corrected fixture to compare results.
5. Use **Job history** to reopen either job. Cancelling preserves completed checks and produces an incomplete report.

Standalone demo jobs run a scripted fixture. The target URL is recorded as metadata. Screenshots come from the local sample storefront in `scripts/capture-fixture.mjs`. Browser local storage retains demo jobs and replay positions between visits.

## Verification

```sh
npm run lint
npm test
npm run build
npx playwright install chromium --only-shell
npm run test:ui
```

Browser tests start a production preview on port 4173 and cover the demo lifecycle, evidence, report downloads, canvas selection, mobile layout and persistence. To use an existing Chromium installation, set `PLAYWRIGHT_CHROMIUM_EXECUTABLE_PATH` to its executable path.

## Architecture

- **Inspection model** — typed, sequenced events describe assignments, checks, findings and report completion. Check results determine progress and verdicts. A passed check stays out of the findings count.
- **Zustand session** — owns the selected job, playback clock, speed, cancellation and browser-local history. Reload pauses a run at the saved position.
- **Phaser renderer** — accepts events and the playback clock through a React bridge. Tiled object paths define station-to-car movement. The car, shutter, crew, warning markers and movable tools render independently. The scene loads on demand.
- **React interface** — provides job intake, findings, activity, crew details, reports and history. Native dialogs support keyboard navigation. The roster and job summary provide alternatives to selecting sprites. Reduced-motion preferences apply to scene movement and UI transitions.

The local service and the demo share the garage scene and inspection panels. The next deployment milestone adds isolated cloud workers, a persistent queue and owner-scoped remote storage.

See [PLAN.md](PLAN.md) for scope, [PROGRESS.md](PROGRESS.md) for verification status and [ASSETS.md](ASSETS.md) for the artwork, generation prompts and animation frames.

