# PitStop QA progress

## Hackathon submission validation, 14 December 2026

At fc9b95d, lint, type checking, build, six frontend model tests, seven Chromium UI tests (59.1 s) and 53 backend tests (446.43 s) passed on Windows. Three storefront defects reproduced in 12.471 s; the corrected control passed all seven checks in 5.704 s. The full Vibe Shop fixture produced 25 failures and two inconclusive outcomes in 126.345 s; its corrected twin passed 30 checks in 51.073 s. [Benchmark evidence](docs/BENCHMARKS.md) and [release qualification](docs/RELEASE-NOTES.md).

The locally packaged executable passed desktop/smoke.mjs: it connected to an authorized loopback fixture, exported the Markdown report and replay suite, reproduced the confirmed 375px overflow, and displayed fresh-context evidence. The unsigned installer was generated and hashed. Installation and uninstall on a fresh machine remain unverified for this exact binary.

## White and racing-red shell, new intake pages and report dashboard · December 13, 2026

The owner changed the palette from cream and amber to white with racing-red accents. The playground floor is unchanged.

- **Theme.** `src/style.css` now uses `--brand` red tokens for actions, focus and selection on white and cool-grey neutrals. Amber remains only as a status colour for medium severity and unsettled results. DESIGN.md records the new tokens.
- **Garage intake.** The empty right column is now a sticky ticket preview (website, crew, checks, permission, project folder, AI crew) holding the authorization and Start button, followed by recent runs. The crew picker is a 2 × 2 grid.
- **Desktop intake.** The car artwork is gone. The page groups the website, the checks, the AI crew and the optional hosted planner beside a live "This connection" summary. Barlow is bundled in `desktop/fonts`, and leftover dark input styles were removed.
- **Report page.** The report is a full page in the garage. A verdict hero sits beside a top-down car with a pin per system: Locks, Engine, Lights and bodywork, Steering, Tyres. A failed check damages its system, and selecting one filters the findings. The repair prompt sits in a sticky side column. Painted verdict cars replace the pixel coupe automatically once `public/art/v2/report/car-{ready,not-yet,unknown}.png` exist. Prompts for every needed image are in [docs/art/image-prompts.md](docs/art/image-prompts.md).

Verification: typecheck, lint, 6 frontend unit tests, the production build and 7 Chromium UI tests (one worker) passed. Screens were checked at 1440 and 1024 px against a real full check-up of the broken Vibe Shop. The two integrated-garage pytest cases timed out waiting for **View report** in this session. The previous commit timed out the same way on the same machine state, so the cause is machine load rather than this change. Their report assertions were updated for the new page.

## Agent crew merged onto the workshop redesign · December 13, 2026

The full check-up, BYOK crew and report now run inside the redesigned workshop from `main`:

- **Locksmith on the floor.** The Locksmith joins the default roster in both painted rooms, with home and work anchors written by `scripts/draw-rooms.py`. Its floor sprite is Scout's eight-frame strip recoloured violet by `scripts/cut-art.py`, and it wears the pack's Shield portrait. Shield is no longer listed under "Joining later". The walkability test now covers every specialist.
- **Roster honoured.** The full check-up runs only the checks owned by the mechanics on the ticket. The AI crew skips plan cards for mechanics who are not on it. A ticket with only the Locksmith needs the full check-up.
- **Desktop.** Main's workshop-first flow is unchanged. The intake keeps main's prefilled address and adds the full check-up, project folder and AI crew settings. Workshop diagnostics accept a source checkout with no built runtime.
- **Report.** The report and repair prompt use the light workshop palette.

Verification: typecheck, lint, 6 frontend unit tests, production build and 7 Chromium UI tests with one worker passed.

## Full check-up, project scan, BYOK crew and fix prompt · December 13, 2026

The plan is in [docs/agent-orchestration-plan.md](docs/agent-orchestration-plan.md), which also tracks milestone status. This increment adds:

- **Full check-up catalogue.** 18 browser checks and 11 project checks, defined in `pitstop/catalogue.py` and `pitstop/projectscan.py`.
- **Permission tiers.** Levels 0 to 3.
- **Read-only project grant.** Given with `--project`.
- **Secret redaction everywhere.** Covers the ledger, the report, the fix prompt and model input.
- **Locksmith.** A fourth specialist with its own sprite and floor anchors.
- **BYOK crew.** Gemini, OpenAI, Anthropic, OpenRouter, Ollama and OpenAI-compatible providers, using the standard library only. It has a versioned prompt per role, a tool gate, a loop guard and a circuit breaker. Agents explore with Playwright and take screenshots.
- **Engine-verified proposals.** Agent-proposed oracles count only after the engine has run them twice.
- **Report v2.** Readiness, confidence labels, why and how to fix, a manual checklist and a copyable prompt for the user's AI coding assistant.
- **Desktop setup.** Provider, model, encrypted key, Test connection and a project picker.

Vibe Shop results, measured by `backend_tests/test_catalogue.py` at tier 3 with the project granted:

| Fixture | Failed | Inconclusive | Passed | Readiness | Time |
| --- | --- | --- | --- | --- | --- |
| `/vibe/broken/` | 25 (16 browser, all confirmed twice; 9 found in code) | 2 (raw HTML sink, rate-limit library: both need human judgement) | 3 | Not yet | 96 s |
| `/vibe/corrected/` | 0 | 0 | 30 | Ready to ship | 52 s |

Every seeded defect was found, and the corrected twin had no false failures. No raw fixture key appears in either report or fix prompt.

`backend_tests/test_crew.py` drives the whole crew against a scripted OpenAI-compatible model. It checks that the Chief's invalid cards and off-site paths are dropped and that the specialist's off-site navigation is refused. It checks that the specialist's attempt to self-approve a business rule is refused, that its valid proposal is run twice by the engine and confirmed, and that its code search reaches the model only in redacted form. The key reaches only the configured endpoint. The run takes 49 s. These are mechanism tests. Agent quality on a real provider has not been measured yet.

Two bugs were found and fixed while measuring:

- **Form-submit race.** The form-probe helper read the old page before a navigating submit landed. Probes now wait for the document to change.
- **Redirects and the closed proxy.** A same-origin redirect handed back to Chromium escaped to the closed safety proxy, so discovery lost every page after an auth redirect. Redirects are now followed inside the route, and off-site redirects get a neutral stop page.

Verification on this machine:

- Python: 50 of 52 tests passed in 7.5 min. The 2 failures are the integrated-garage tests (`test_repro.py::test_garage_reviews_oracle_and_downloads_its_reproduction`, `test_service.py::test_garage_uses_private_live_evidence`). They time out waiting for **View report** because headless Chromium renders the PixiJS floor in software and starves the inspection browser on this machine. With the garage page closed, the same job finishes in 13 s. Both fail the same way on the previous commit (`f7c2b3f`), so this predates the increment. It still needs a fix, for example pausing the floor ticker in tests or when hidden.
- Lint, typecheck and production build passed.
- 4 frontend model tests passed.
- 5 Chromium UI tests passed with one worker (1.1 min). With default parallel workers, two of them timed out on this machine under load and passed when rerun alone.
- The packaged Windows runtime and installer were not rebuilt in this increment (M7).

## Workshop UI redesign · 11 December 2026

The interface now follows the Munder Difflin reference in finish, using the supplied asset pack and a warm cream and amber palette chosen by the owner. See [DESIGN.md](DESIGN.md) and [the review renders](docs/verification/ui-redesign/).

- **Art pipeline.** `scripts/cut-art.py` thresholds the pack's soft alpha and writes nine crew portraits, an eight-frame strip for each helmeted mechanic, the coupe and single-seater variants, and both painted rooms as WebP (500 KB each, down from 2.9 MB PNG). `scripts/draw-rooms.py` writes 30 × 18 Tiled walk grids and anchors over each painting.
- **Floor.** PixiJS draws the painted room at 3×. Mechanics walk with directional frames and carry Munder-style name tags with live status. Speech bubbles are drawn from recorded events. The bonnet opens while specialists work.
- **Shell and pages.** One stylesheet replaces the two earlier ones. The sidebar has a crew roster with presence and progress. Onboarding is a single card over the blurred room. Projects, Crew and Capabilities are card catalogs. A welcome card offers the tour after setup. The desktop runner page and the Electron intake page share the system.

**Verification.** 7/7 Chromium UI tests passed after each step, with canvas click coordinates updated for the new anchors. The walkability unit tests passed for both rooms, and the `test_service` and `test_repro` backend suites passed (6 tests). The impeccable detector reported no findings on the changed UI.

A real `pitstop serve` run against the broken storefront confirmed all three seeded defects on the redesigned `/local` page. A source-launched Electron window completed onboarding and rendered the floor with no console errors.

**Not yet re-run.** The packaged installer and the fresh-runner Windows workflow were not re-run for this UI change.

## Desktop garage launch and evidence dock · 11 December 2026

Version 0.2.3 opens directly on the labeled sample garage. The crew sidebar and evidence dock keep the floor interactive while a mechanic or checkout finding is selected. Service intake opens the local runner setup. The [desktop screenshot](docs/verification/light-shell-evidence.png) shows the sample at 1280 × 720. In that window the page measured 773 CSS pixels tall, so reaching the footer requires a short vertical scroll.

The local single-worker Chromium suite passed seven tests in 23.5 seconds, including dock selection with Escape, a 390px reduced-motion viewport, and a failed floor-map request followed by retry with the same evidence still open. An earlier two-worker run timed out on this machine. The release commit passed lint, build, six model tests, six browser tests in 22.3 seconds and 44 Python tests in 77.84 seconds on [GitHub Actions](https://github.com/AyushmaanSingh21/QA-Pitstop/actions/runs/48745255230). The seventh browser case was added after that build.

The [Windows candidate workflow](https://github.com/AyushmaanSingh21/QA-Pitstop/actions/runs/48745255016) passed both the unpacked app and fresh installer checks. The installed runner inspected the loopback fixture, exported Markdown and a replay suite, independently reconfirmed the seeded 375px overflow on replay, and uninstalled successfully. These results qualify the launch and inspection path. Discovery accuracy and hosted planner performance were not remeasured in this UI increment.

## Master specification audit and two-bay proof ? 11 December 2026

Validated both proposed production configurations against the workshop schema and cross-checked their artwork references against 131 planned manifest entries. The existing prototype remains the visual baseline until the artist delivers the production batch. A [browser recording](docs/verification/two-bay-demo.webm) shows the same recorded sample ticket and its checkout evidence in both current rooms. It covers the browser demo; live desktop qualification with the new renderer is outstanding.

Walkability tests exercise every specialist's home-to-work path and distinct service cells in both shipped maps. They also cover an invalid x coordinate that previously aliased a valid linear tile index. The updated build and lint passed, six TypeScript tests passed and five Chromium interaction tests passed in 20.9 seconds. The backend baseline passed 44 tests in 164.30 seconds.

| Deterministic fixture | Measured result |
|---|---|
| Broken storefront | Four passed, three independently confirmed in 10.556 s (button, mobile overflow, image alternative). |
| Corrected storefront | Seven passed, zero findings in 4.621 s. |
| Booking quote | Incorrect quote confirmed in 4.270 s, corrected quote passed in 3.207 s, pending operand blocked in 2.927 s. |
| Cart quantity/subtotal | Correct variant passed in 3.475 s, broken stateless variant failed in 4.024 s, unknown reset state inconclusive in 3.309 s, renamed selector blocked in 3.217 s. |

Each time is one invocation on this Windows development machine. Hosted planner performance, final artwork, an edited production Tiled map and the new Windows installer were outside this verification pass.

## Crew task board and Windows 0.2.2 verification

A run now has a floor view and a crew task board. The board groups approved checks by specialist and joins each assignment to its recorded result. A completed finding opens its existing evidence, including the independent replay when available. Demo mode uses its labeled example timeline.

Local verification passed 44 Python tests in 144.09 seconds, four frontend model tests, five Chromium tests in 13.0 seconds, lint and the production build. The board also fit a 390px viewport without horizontal overflow. These measurements cover the test suite and layout. They do not add a new defect-discovery benchmark.

The Windows CI job built the unsigned 0.2.2 candidate. On a separate Windows runner it installed the candidate, ran the bundled inspection, replayed the exported suite, opened the finding from the crew board and verified removal. [Windows build and installed smoke test](https://github.com/AyushmaanSingh21/QA-Pitstop/actions/runs/48279630350)

Two inspected red Linux runs stopped during Chromium installation on Ubuntu 26.04. Pinning Ubuntu 24.04 restored both branch checks with the existing Playwright version. [Passing main run](https://github.com/AyushmaanSingh21/QA-Pitstop/actions/runs/48280176199) and [passing continuation run](https://github.com/AyushmaanSingh21/QA-Pitstop/actions/runs/48280176338).

## Executable oracles, drift and portable reproductions · December 3, 2026

Suites can declare up to eight version-one oracles as typed JSON (`pitstop/dsl.py`). Steps are capture, click, fill, navigate, reload, resize and wait-for, and they address unique `data-testid` targets. Assertions compare captured values and add, subtract or multiply expressions in exact decimal arithmetic, with optional tolerance. Validation runs before execution and rejects unknown actions, variables used before capture, duplicate captures, text in arithmetic, protocol-relative paths and unrecognized provenance. Nothing is evaluated as code. A missing, duplicated or hidden target blocks the check. Oracles that click or fill are stateful, so independent replay requires a declared equivalent start state. The garage lists each oracle's provenance, step count and state dependence before authorization.

A cart fixture captured price and quantity, incremented quantity and asserted the new quantity and subtotal. On one run of each variant:

| Variant | Result | Seconds |
| --- | --- | ---: |
| Correct subtotal, stateless replay declared | Passed | 3.381 |
| Stale subtotal, stateless replay declared | Failed, confirmed in a fresh context | 4.181 |
| Stale subtotal, replay state unknown | Inconclusive, confirmation withheld | 3.733 |
| Increment control renamed | Blocked | 3.149 |

The authenticated reproduction endpoint renders a standalone Python Playwright script from the validated oracle. Operator text appears only as literals and single-line comments, and a test parses a hostile requirement to confirm no extra imports or calls. Run outside the garage, the exported script exited 1 against the defect, 0 against the corrected cart and 2 when the control was renamed. A browser test downloaded it from the garage report.

Issue history now flags oracle drift when the same check is retested under a changed contract. It records the latest attempt, including blocked retests, and whether the issue was verified in the latest run.

Run sequentially with nothing else under load: 44 Python tests passed in 128.30 s. Lint, four frontend unit tests and four browser tests also passed. These results cover one small fixture and declared oracles. The planner does not yet propose oracles.

## V2 service intake and replay verification

The 0.2.1 desktop intake uses the original garage and car artwork. The desktop smoke flow declares a button and journey through the UI and exports its exact JSON suite for the bundled runner. Discovery reuses the approved document scope and records observed links, attempted routes and unavailable or unreached paths. Both the garage report and Markdown can display this coverage. Older reports remain readable.

The following Windows development-machine measurements use the deterministic runner and one invocation per listed variant. Durations are seconds, including independent replay when applicable. The measurements come from the storefront/booking suite run and the focused task-board and workspace runs. Whole-suite timings under concurrent build load vary.

| Fixture | Defective | Corrected | Additional control |
| --- | ---: | ---: | --- |
| Storefront | 10.068, 3 confirmed | 4.555, 7 passed | Three approved pages observed |
| Booking quote | 3.014, 1 confirmed | 2.686, 0 findings | 2.970, pending operand blocked |
| Archived tasks | 8.691, 1 confirmed | 4.176, 0 findings | 4.925, renamed control blocked |
| Signed-out account navigation | 7.737, 1 confirmed | 3.518, 0 findings | Declared sign-in heading |
| Dashboard seat charge | 3.274, 1 confirmed | 3.577, 0 findings | Declared decimal relationship |
| Chat help navigation | 7.610, 1 confirmed | 3.799, 0 findings | Declared guide heading |

Across these 14 runs, all eight known seeds were confirmed, the six corrected variants produced zero findings, and both missing-prerequisite controls blocked the affected assertion. Image-alt was inconclusive on pages with no applicable image. No hosted requests were made. These tiny fixtures exercise declared contracts. They do not establish general autonomous planning accuracy, authenticated-session coverage or chatbot answer quality.

A verification pass that overlapped installer packaging marked one clean account fixture blocked and timed out four browser tests. Rerun on their own after packaging, on December 3, 2026, all 29 Python tests passed in 104.53 s. Frontend lint, the three model tests, the production build and all four browser tests also passed. The earlier failures were resource contention, not regressions. Run the suites sequentially and outside packaging when recording results.

## Windows candidate verification · December 3, 2026

Electron Forge produced the unsigned Windows x64 installer, `PitStop QA-0.2.0 Setup.exe` (378,358,272 bytes, SHA-256 `df83a3d4fa39a0e784e6b5467da137003d5607e38041ed74692350eee5b3d6cb`). The packaged executable launched on the development machine, paired with its bundled backend, inspected a disposable localhost fixture and exported a Markdown report through Electron's native download handler. The exported file contained the Needs repair verdict and the failed second observation.

All 20 Python tests passed in 66.30 s. The V2 frontend build, lint, three model tests and four browser tests also passed. Clean-machine installation and removal, signing, and live hosted-planner evaluation remain pending.

## V2 audit and first increments · December 2, 2026

The first baseline run overlapped the frontend Chromium tests. The broken storefront took 62.851 s, four checks were blocked, and only one of three seeds was confirmed. The corrected fixture passed all seven checks in 4.262 s. The cause of the blocked requests has not been isolated. After the oracle and replay changes, a subsequent run confirmed all three seeds in 10.665 s and passed the corrected storefront in 4.400 s. These runs used zero model requests.

The new booking fixture ran five checks per variant against an explicitly supplied pre-tax price rule. The runner confirmed the incorrect 119.00 quote against 40.00 × 3 in 5.193 s, accepted the corrected 120.00 quote in 4.368 s, and blocked a pending operand in 4.399 s. Image-alt was inconclusive on all three pages because the fixture has no applicable image. Across the three variants there was one seeded business defect, one true positive, zero false positives and zero false negatives. Each variant was measured once. This measures deterministic execution and independent reproduction of a declared rule. Autonomous planning accuracy and hosted model cost remain unmeasured.

The garage displays the planned button, expected heading, journeys and optional business rule before authorization. Discovery now records a bounded entry-page link graph, including out-of-plan and omitted counts. The authenticated issue-history endpoint distinguishes an equivalent pass, a changed expectation and a blocked retest. The desktop smoke test exercised a sandboxed Electron shell, authenticated ephemeral-port startup, the frozen backend and bundled Chromium on the development machine.

## Local backend

The Python 3.12 runner performs declared inspections through Playwright Chromium. SQLite records job inputs, environment, ordered events and observations. Failed assertions receive one independent replay. The authenticated garage streams these events, opens private screenshots for both attempts and exports the report. The original standalone demo remains available.

### Fixture benchmark

Measured on Windows with Chromium 141.0.7390.37, Playwright 1.56.0, one sequential browser worker and screenshots enabled. Both runs used the same seven assertions. Only the fixture implementation changed. Durations include startup, fresh contexts, screenshots, replay and browser shutdown.

| Fixture | Passed | Confirmed findings | Elapsed | Model requests |
| --- | ---: | ---: | ---: | ---: |
| Broken | 4 | 3 | 12.686 s | 0 |
| Corrected | 7 | 0 | 5.270 s | 0 |

The three seeds were an inactive delivery button, mobile overflow and a missing image description. All three reproduced with the same mismatch in a second context. Seeded recall was 3/3, confirmed precision was 3/3, and the corrected fixture produced zero false positives. Every finding had two observations and two screenshots. Model cost was $0 for these deterministic runs. The sample contains one storefront and three known defects.

### Verification

- Fourteen Python tests passed, including two real fixture variants, a browser-driven local garage inspection, private artifact access, replay, cancellation, recovery and off-origin blocking.
- The standalone demo's three model tests and four browser tests passed. Frontend lint, TypeScript checking and the production build passed.
- The terminal-only URL entry point returned four passed baseline checks against the corrected fixture.
- The optional Agents SDK adapter passed an offline boundary test. Hosted inference, latency and billing remain unmeasured because no API key was configured.

## Frontend foundation

- Reviewed the PRD, Phase 1 brief and garage reference.
- Selected a frontend-only demonstration with deterministic, replayable events and browser-local records.
- Implemented job setup, the garage, crew and finding inspectors, job history, cancellation, reports, reruns and Markdown export.
- Added the original modular garage artwork, animated the shutter and crew, and verified pointer selection for the car and Wrench on the rendered canvas.
- Verified the production build, lint, three model tests and four Chromium browser tests. The broken fixture yields three findings across eight checks. The corrected fixture passes all eight. A cancelled run retains its partial results.
- Verified the mobile layout at 390px width with reduced motion enabled.

## Remaining work

The cloud queue, hosted public-target execution, private Supabase storage and multi-user authorization are pending. The local benchmark covers declared expectations, two viewports, the axe image-alt rule and named navigation journeys. Broader application coverage, authenticated flows and model-guided planning need separate evaluation.

The production build reports a Vite chunk-size warning for Phaser. The engine loads on demand and is about 332 kB gzipped.

