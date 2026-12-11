# PitStop QA

A website QA service station with an interactive pixel-art garage. The standalone frontend offers a scripted demo. The local Python runner uses Chromium to inspect an explicitly approved development site, records measurements and optionally captures screenshots, and repeats failed assertions in a fresh context.

## Interface and artwork

The interface follows the workshop design system in [DESIGN.md](DESIGN.md): warm paper, one amber accent, and a framed pixel-art room. Product context for design work is in [PRODUCT.md](PRODUCT.md).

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

