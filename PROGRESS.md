# PitStop QA progress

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

