# PitStop QA progress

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

