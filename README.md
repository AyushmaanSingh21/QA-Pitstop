# PitStop QA

A frontend demo of a website QA service station. Watch three specialist mechanics inspect a sample storefront in an interactive pixel-art garage. Select a mechanic for its activity log, the car for the job summary, or a finding for reproduction steps and a sample screenshot.

## Run locally

![PitStop QA garage with the crew inspecting a teal car and two simulated findings](docs/garage-preview.webp)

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

All jobs run a scripted fixture. The target URL is recorded as metadata. Screenshots come from the local sample storefront in `scripts/capture-fixture.mjs`. Browser local storage retains jobs and replay positions between visits.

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

The next PRD milestone is an authenticated backend supplying real browser results, private artifacts and replayable events. Demo timings and fixture screenshots describe the scripted experience only.

See [PLAN.md](PLAN.md) for scope, [PROGRESS.md](PROGRESS.md) for verification status and [ASSETS.md](ASSETS.md) for the artwork, generation prompts and animation frames.

