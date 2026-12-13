# PitStop QA — Master product, desktop UX and engineering plan

Revision: 11 December 2026 · Implementation specification for Codex

## 0. Decisions and scope

This plan expands `garage-playgrounds-and-journey.md` (9 December 2026), the prior PRD and V2 architecture discussions. **PixiJS is the confirmed renderer**; this supersedes earlier Phaser recommendations. Retain the working Phaser implementation until PixiJS achieves parity, then remove it. Do not rebuild the backend. Read the existing repository, PLAN.md, PROGRESS.md, ASSETS.md, DESKTOP-EXPERIENCE-PLAN.md, crew-orchestration-and-permissions.md and earlier PRDs before making changes. The latter files were referenced by the supplied plan but were not independently inspected for this consolidation; reconcile their interfaces during the audit. Record contradictions and decisions explicitly.

PitStop is a downloadable local-first QA workshop: a customer's website is the vehicle, the QA specialists are mechanics, the Crew Chief supervises the inspection, and the service ticket records actual tests and findings. The software testing engine is the product; the living workshop makes its activity understandable. Target solo developers, indie hackers and small teams preparing websites for release.

- Default light desktop shell, original motorsport identity, two launch playgrounds: **Old Garage (Classic Garage)** and **Grand Prix Pit Lane**. Restoration Studio is later.
- A playground is cosmetic; a suite defines tests. Switching playgrounds never changes a job, its outcome, or model usage.
- Windows x64 desktop first; browser-connected local runner and standalone labeled recorded web demo retain the same event projection. No cloud worker, mandatory account or remote database for this release.
- Existing deterministic testing is the dependable baseline; AI planning and discovery are optional extensions. Only advertise implemented capabilities. Do not depict repairs, concurrent work, or autonomous discoveries that did not happen.
- Prior user-reported baseline: broken storefront 3/3 seeded defects detected and independently reproduced in 12.7 s; corrected storefront 7/7 checks passed in 5.3 s; 21 automated tests passed, zero model calls in both benchmark runs. Recheck current results rather than assuming these are still current.

## 1. Reference research and design principles

The supplied plan identifies the public Classic office's Tiled/PNG atlas renderer, collision and spawn metadata, four-direction BFS routes, theme definitions and state-driven character containers as the construction pattern. It does not establish the exact asset composition of other Munder simulations. Reproduce the separation of responsibilities, not its branding, proprietary assets or unrestricted terminal permissions.

Pinned Munder Difflin source references (from existing plan):
- [Renderer](https://github.com/HarnessMD/munder-difflin/blob/2108cc7d71778a271b466b8ba57615445a145263/src/renderer/src/scene/office/TiledMapRenderer.ts)
- [Pathfinding](https://github.com/HarnessMD/munder-difflin/blob/2108cc7d71778a271b466b8ba57615445a145263/src/renderer/src/scene/office/pathfinding.ts)
- [Theme registry](https://github.com/HarnessMD/munder-difflin/blob/2108cc7d71778a271b466b8ba57615445a145263/src/renderer/src/scene/office/themeRegistry.ts)
- [Live floor](https://github.com/HarnessMD/munder-difflin/blob/2108cc7d71778a271b466b8ba57615445a145263/src/renderer/src/scene/office/OfficeFloor.tsx)
- [First-hour walkthrough](https://munderdiffl.in/blog/your-first-hour-with-munder-difflin/)

Additional references to inspect: [Pixel Agents](https://github.com/pixel-agents-hq/pixel-agents), [Star Office UI](https://github.com/ringhyacinth/Star-Office-UI), [PixiJS](https://pixijs.com/), [Tiled](https://www.mapeditor.org/), [LibreSprite](https://github.com/LibreSprite/LibreSprite). Verify availability, versions and licences before adopting code or assets. These are research leads, not a fresh source audit.

Visual references from existing plan: [Amberley village garage](https://www.amberleymuseum.co.uk/explore/explore-transport/village-garage/), [National Motor Museum](https://www.beaulieu.co.uk/attractions/national-motor-museum/), [Audi pit photography](https://www.audif1.com/en/news/2026/monaco-grand-prix-galleries), [McLaren garage build](https://www.mclaren.com/racing/team/working-round-clock-3188787/). Borrow physical relationships and scale, not real liveries or logos. Later: [Porsche Museum workshop](https://www.porsche.com/international/aboutporsche/porschemuseum/aboutthemuseum/workshop/).

## 2. Original design system

Use the supplied light-theme mockups as composition and mood references, not as flat runtime backgrounds. The current screenshots show excessive empty floor, small car, sparse repeated furniture, large headings and website-style margins. Replace these with a full-window desktop workspace and richly textured but navigable scenes. The original bottle-green car and teal cabinets can remain in Old Garage; Grand Prix has its own original racing livery.

| Token | Value |
|---|---|
| App background / Paddock | #F5F2EB |
| Surface | #FFFFFF |
| Asphalt text | #20272E |
| Racing red | #C64036 |
| Industrial amber | #DDA52D |
| Success | #297A58 |
| Border | #DEDAD2 |
| Muted text | #6D7379 |

Use Barlow Condensed (headings), Inter (body), JetBrains Mono (technical details), subject to licence and bundling review. Pixel font only for in-world signage and small decorative labels. Use restrained checkered flags, racing stripes, service stickers and mechanical icons. Avoid generic gradients, excessive yellow, oversized cards and copying Munder's appearance. Accessible contrast, visible focus and statuses expressed with words/icons as well as color. Optional dark theme later; both workshop choices work in light theme.

## 3. Desktop workspace

Use a persistent resizable application shell rather than a scrolling webpage.

- Compact top bar: PitStop logo, project, playground, live/demo/replay status, actual elapsed time and progress, start/cancel and supported controls, window controls. No fake pause button for an unpausable live runner.
- Collapsible left sidebar: Workshop, Projects, Service Runs, Findings, Test Plans, Reports, Crew, Capabilities, Settings, Help. Show recruited mechanics with portraits, roles, provider/model if applicable, statuses and Add Mechanic.
- Main canvas: maximum available area; toolbar for Workshop, Test Plan, Browser Activity, Application Map, Console/Network where supported. Zoom/fit and keyboard-accessible object selection. Preserve canvas visibility when evidence opens.
- Resizable right dock: one contextual inspector. Worker = current check, actual tool actions, recent activity, attempts; car = service ticket; Chief = assignments, approvals, budget, report; finding = evidence, expected/observed, reproducibility and history. Tabs for logs, findings, evidence. Unsupported telemetry not fabricated.
- Compact bottom timeline/crew roster and optional Chief command composer. Composer supports implemented natural-language workflows only; deterministic mode offers structured controls. No duplicated giant cards below the viewport.
- On narrow desktop/phone web widths use collapsible panes/bottom sheet and accessible HTML crew list. On graphics failure preserve all functional controls in HTML. Support reduced motion and low-resource mode.

## 4. First launch through repeat use

Preserve the existing plan's garage-first flow: a working garage behind a small setup panel, not a mandatory account wall. Persist setup and drafts locally; Back restores selections. Returning users land on their floor with recent tickets.

| Step | Interaction and resulting state |
|---|---|
| 1 Welcome | Try the sample or Bring my project. Explain local testing, optional hosted model requests and demo/replay distinction. Desktop pairs bundled runner automatically when needed. Standalone web offers recorded visit and link to desktop installer. |
| 2 Workspace | Name garage, optional storage location, technical/simplified report detail preference. Preference changes presentation, not capabilities. |
| 3 Pick playground | Real previews from the two built rooms with same parked project and crew. Select Old Garage or Grand Prix. Store independently of project/suite. |
| 4 Meet Crew Chief | Name/portrait, deterministic mode by default, optional OpenAI BYOK, supported model and budget. Explain supervisor role. No unsupported provider or arbitrary shell command. |
| 5 Recruit mechanics | Default Wrench, Polish and Scout; select supported specialists and see capabilities/inputs. Persist roster; selection affects actual plan. |
| 6 Readiness | Actual backend, Chromium, storage and optional provider checks; retry/recovery. Optional notifications separately. Explain what data may be sent to hosted AI. |
| 7 Enter workshop | Add first project or sample; short skippable tour: select Chief, open ticket, find Wrench, open inspector. Replay tour from Help. |

Project setup: name, authorized loopback HTTP URL, description, requirements, critical journeys, optional read-only selected repository folder, approved test credentials, allowed actions and exclusions. Save draft and validate inputs; never silently expand scope. User starts their website themselves. No SDK or deployment required.

Service intake: select project → select suite (Quick Inspection / Full Service / Custom / Regression Retest, mapped to real supported checks and budgets) → choose specialist presets → supply route, goal, expected outcome, repeatability/reset condition and prerequisites → Chief proposes plan (discovery only if implemented) → review checks and state-changing actions → approve → Start inspection. Authorization belongs on each ticket, not a blanket setup permission. Missing inputs identify affected checks. Show car arrival, actual assignments, execution, reproduction and confirmed evidence. On completion, open service sheet, copy/export repair handoff, choose corrected build/target, approve and retest. Sample includes broken and corrected variants; show observed outcomes side by side. **Replay this visit** never invokes a runner; **Run checks again** executes a new authorized run.

## 5. Crew and capabilities

One supervisor, not an unconstrained collection of terminals. Preserve stable backend role IDs even if names and costumes change. Agent templates define real check capabilities, input schema, tools, supported provider, permission scope, work anchor, display name and art. Roster persists per workspace; per-job approved checks determine actual work. Do not remove a historical role or active assignment when removing a mechanic from future runs.

| Role | Actual baseline and future extension | Visual action |
|---|---|---|
| Crew Chief / Race Engineer | Supervisor; deterministic plan and optional hosted prioritization; later grounded discovery and oracle planning | Desk, clipboard, assignments, radio, service slips |
| Wrench | Document response and declared button/heading; later business logic, state, boundary and negative tests | Bonnet/nose inspection and tools |
| Polish | Overflow at 1440 and 375 and axe image-alt baseline; later geometry, accessibility and vision checks | Side panel, inspection lamp, cleaning loop |
| Scout | Up to two declared journeys, destination path and heading; later bounded persona journeys | Driver door/cockpit, tablet |
| Turbo, Inspector, Circuit, Shield, Replay | Future performance, accessibility, API/network, authorized security, regression specialties; enable only with tested underlying checks | Appropriate diagnostic stations |

Crew page: template library with portraits, role, capabilities, prerequisites, status (available/planned), Recruit. Configuration dialog: name, appearance, role, supported check categories, tool permissions, provider/model if implemented, budget, project scope, goal and success condition. Advanced runner details expandable. No permission-bypass shell flag, no arbitrary terminal execution. Additional agents don't automatically mean additional model processes; capacity constrained by real stations and runner capabilities. Allow rename, enable/disable, remove, inspect history. Keep repo context read-only; repair handoff export only unless separately authorized repair integration exists.

## 6. Workshop art direction and spatial layout

### Old Garage — default
Neighborhood mechanic near dusk. Old brick, cream enamel, faded teal cabinetry, worn concrete, honey-colored lighting. North shutter; north-facing bottle-green coupe centered on lift. Chief counter northeast; Wrench west parts bench/pegboard; Polish east twin inspection lamps; Scout key rack and checklist near entry. Clear aisle circles car. Cluster tools along walls, keep working positions open. Bonnet opens during functional inspection, lamp rolls to side, Scout checks driver's door; confirmed finding becomes paper job slip at Chief's desk. Add beams, windows, plants, oil drums, shelves, posters, cable coils, small wear details without cluttering walkability.

### Grand Prix Pit Lane — second launch playground
Top-down pit lane visible across north edge, short entry to nose-up open-wheel car in central box. Graphite floor, ivory markings, cool steel cabinets, original team accent, bright service area. Pit wall Chief desk, recessed wheel racks, inspection gantry, driver station, tire stacks, service boom, telemetry screens, wheel markings and trolleys. Wrench works by nose; Polish uses rolling inspection screen; Scout checks cockpit. Confirmed finding becomes telemetry card; awaiting answer appears on Chief radio. Same QA semantics as Old Garage; no faster tests because of theme. Original uniforms and livery; no real team branding.

### Restoration Studio — later
Glass-walled bay, pale terrazzo, bare-metal coupe, orderly instruments and history rail of prior service tickets. Only prototype after both launch environments pass same scenario.

## 7. PixiJS rendering and simulation architecture

Use actual authored raster pixel-art tiles/atlases + Tiled maps + code-driven movement + conventional React UI. Static composite art is acceptable as a noninteractive base layer if grid-aligned and source layers remain editable; do not use a full dashboard mockup or one flattened room as the final world. Separate occluders and interactive props. Use the same orthographic top-down camera with visible south-facing furniture surfaces; no cinematic perspective as the navigable map.

Proposed art grid: 16×16 logical pixels; prototype 40×24 tiles (640×384) or adjust after laptop readability test. Existing baked background is 960×540 according to supplied plan; do not stretch assets to it blindly. Choose one grid and scale across both themes. Character frame starting point 32×48, consistent feet anchor, vehicle sized relative to characters and clearance. Use native grid, nearest-neighbor filtering, pixel-aligned transforms and integer scaling where practical; disable antialiasing for pixel textures. Preserve aspect ratio, crisp text outside canvas, frame cap/idle throttling, reduced motion, no heavyweight shaders. Validate actual PixiJS version APIs.

Render order: ground → floor markings → low props → depth-sorted actors/vehicle/mid-height props (foot/ground contact) → foreground/overhead occlusion → lighting/effects → selection/status labels. React owns canvas creation, resizing and disposal; one scene/event subscription. Theme registry loads map and atlas metadata; cache/dispose resources appropriately. No renderer-specific state in the QA engine.

Theme manifest: id, name, preview, map JSON, tilesets/atlas, logical dimensions, tile size, palette, car variants, costume/sprite definitions, collision grid, entry/service/exit anchors, Chief desk, home and work anchors per role, handoff and report board, prop anchors, lighting, animation mapping, max crew capacity. Tiled object layers name anchors; collision includes furniture/car; build-time validation catches missing/unreachable anchors, incorrect frame geometry and overlapping service slots. Derive previews from built rooms.

Movement: four-direction deterministic BFS on unweighted grid (A* if justified), stable tie-breaking, reserved occupied cells and service positions, route around vehicle/furniture, direction-matched animations, interpolate while rendering pixel aligned. Workers idle at home, walk to assignment, inspect, verify, hand off, return. Role state machine: idle, queued, assigned, walking, working, finding proposed, verifying, awaiting input, blocked, completed, returning, cancelled/error. Animation is presentation, never delays test completion or creates events. Fast runs may jump to outcome. Reduced motion directly places workers. Only actual active worker animates in sequential execution.

## 8. Complete asset production inventory

Create ASSETS.md plus machine-readable manifest before production. Record ID, path, native size, grid/frame size, count/order, anchor, transparency, role/theme, depth layer, source/licence, status, dependencies. Keep source artwork and atlas coordinates; use original art or documented permitted licences. No assets have been generated by this plan. The following filenames/dimensions are proposed contracts to validate in the prototype.

| Batch | Assets | Requirements |
|---|---|---|
| Brand | pitstop-logo.svg, wordmark.svg, app-icon-1024.png, app-icon.ico, checkered-pattern.svg, racing-stripe.svg | Vector for UI, installer icon variants, original design |
| Old Garage base | classic-floor-tiles.png, classic-wall-tiles.png, classic-garage-background.png (optional static composite), classic-garage-foreground.png, classic-garage-lighting.png, classic-garage-preview.png | 16px grid, opaque ground, transparent overlays, previews from built room |
| Old Garage props | classic-door-spritesheet.png, mechanic-workstation.png, chief-office-desk.png, tool-cabinet.png, tire-rack.png, hydraulic-lift.png, cleaning-station.png, diagnostic-machine.png, parts-shelf.png, service-board.png, ceiling-light.png, oil-drum.png, cardboard-boxes.png, indoor-plant.png, safety-cone.png, wall-poster.png, floor-stain-decals.png, key-rack.png, pegboard.png, inspection-lamp.png, paper-job-slip.png | Separate PNGs/atlas regions; shutter and lift states; lamp moves; occlusion where necessary |
| Grand Prix base | pit-lane-floor-tiles.png, pit-garage-wall-tiles.png, grand-prix-background.png (optional), grand-prix-foreground.png, grand-prix-lighting.png, grand-prix-preview.png | Same logical grid and camera, original colors |
| Grand Prix props | pit-garage-door-spritesheet.png, pit-wall-desk.png, telemetry-monitor-spritesheet.png, racing-tool-trolley.png, tire-stack.png, tire-rack-racing.png, wheel-gun.png, front-jack.png, rear-jack.png, spare-front-wing.png, pit-release-light.png, overhead-equipment.png, racing-team-banner.png, pit-lane-barrier.png, trophy-shelf.png, rolling-inspection-screen.png, telemetry-card.png, radio-panel.png | Separate interactive/foreground layers; screens, lights and radio states |
| Classic vehicle | classic-car-closed.png, classic-car-bonnet-open.png, classic-car-door-open.png, classic-car-wheel.png, classic-car-headlights.png, classic-car-shadow.png | Transparent, identical footprint and anchor for variants; proposed 64×112 logical pixels, validate |
| Formula vehicle | formula-car.png, formula-car-engine-cover-open.png, formula-front-wing.png, formula-rear-wing.png, formula-wheel.png, formula-car-shadow.png, formula-car-highlight.png | Transparent, matching anchor and scale; original livery |
| Core portraits | chief, wrench, polish, scout in classic and racing uniforms | 64×64 or 96×96 native PNG, distinct silhouettes, two costume variants each |
| Core sprite sheets | chief, wrench, polish, scout in both themes: idle, walk N/S/E/W, work, tablet/clipboard where applicable, issue reaction, completion, waiting | 32×48 suggested frame; 4–6 walk frames/direction, 4–8 work loop frames; fixed foot anchor, equal cells, no padding unless atlas metadata records it |
| Specialist equipment/effects | wrench-working, polishing, cleaning-bubbles, diagnostic-tablet, engine-sparks, inspection-magnifier, clipboard, mechanic-toolbag, wheel-change, monitor-activity, issue-alert, verification-effect, completion-effect, warning-light | Transparent individual sprites/sheets, small pixel-aligned effects; use only supported event mappings |
| Future portraits/sheets | turbo, inspector, circuit, shield, replay, both costumes | Produce only when capability lands; no fake recruitment |
| Onboarding/empty states | onboarding-welcome, onboarding-workspace, onboarding-workshop-selection, onboarding-chief, onboarding-recruit-crew, onboarding-ready, empty-garage, no-findings, service-complete, service-blocked, launch-ready | Reuse approved scene/portrait compositions; no need to draw each from scratch |
| Optional audio | shutter, car arrival, tool, finding, completion, ambience | Original/licensed, mute and volume, no autoplay nuisance |

Asset workflow: (1) lock orthographic perspective, palette, pixel size and rough tile map; (2) produce empty Old Garage tiles/props and one car + Chief/Wrench; (3) prove movement and depth; (4) produce remaining core sprite sheets and props; (5) mirror workflow for Grand Prix; (6) generate branding, thumbnails and onboarding from approved art. If generating images with AI, use a consistent reference, clean transparency, snap to native grid, manually check silhouette/frames in LibreSprite/Aseprite, export PNG atlas. Avoid inconsistent AI-generated perspective or fake pixelated filters. Temporary art is explicitly marked and replaceable. Prioritize art quality over procedural rectangle placeholders. No need to generate every future specialist now.

## 9. Event ledger and integration

Audit existing event contract; extend only as needed. Ordered reducer keyed by job/run, role, check, attempt and sequence. Existing first-assignment timestamps are insufficient for successive checks; stable IDs per check/attempt. Reconnect from last sequence, deduplicate events, restore current snapshot and selection. Missing historic details show 'detail unavailable'. Project UI state and animation state separate from authoritative ledger. Theme switch reconstructs scene from same snapshot without extra subscriptions/model calls. Use passive replay on saved trace; preserve replay label and controls.

| Recorded event (illustrative names; map existing contracts) | Visual/UX effect |
|---|---|
| job.created / authorized plan | Ticket ready; car arrives |
| worker.assigned / check.started | Role walks to work anchor; actual check shown |
| browser action / observation | Work loop and actual inspector log |
| finding.proposed | Candidate warning, not confirmed |
| attempt.started (verification) | Verification animation |
| finding.confirmed | Job slip/telemetry handoff; evidence opens |
| awaiting_input / blocked | Chief question, paused-for-input or blocked status |
| check.completed / role completed | Update actual progress; return when assigned work ends |
| report.generated / terminal | Service sheet and final verdict; car exit only if visit closed |
| cancellation / error | Stop work and retain completed evidence |

## 10. AI backend: preserve and extend, not rewrite

Retain Python 3.12, FastAPI, Playwright Chromium, Pydantic, OpenAI Agents SDK/Responses API optional, SQLAlchemy/SQLite, WebSockets and independent replay. No LangGraph/CrewAI, distributed queues, graph database or vector database needed for this local-first release. NetworkX is optional lightweight graph processing; persist nodes/edges in SQLite. Hypothesis may support bounded input generation; axe-core and Playwright traces extend existing checks. Keep deterministic mode zero model requests. No model-generated code execution or unrestricted CLI. Optional Codex/other providers later, only supported authentication and explicit opt-in.

Research leads from prior discussion (verify actual methods and reported metrics before adoption): [WebTestPilot](https://arxiv.org/abs/2602.11724) and [implementation](https://github.com/code-philia/WebTestPilot) — symbolic oracle; [WebTestBench](https://github.com/friedrichor/WebTestBench) — end-to-end testing evaluation; [AnyPoC](https://arxiv.org/abs/2604.11950) — independent executable verification; [QA Wolf mapping architecture](https://www.qawolf.com/blog/teaching-an-agent-to-think-like-a-tester-how-we-built-mapping-ai) — coverage-driven application map; [Momentic](https://momentic.ai/blog/how-agentic-testing-works) — constrained actions and cached execution; [QA.tech](https://qa.tech/ai-qa-testing) — context and goal-based testing. Competitor private stacks are not verified. Never claim their benchmark numbers as PitStop results.

### Pipeline
1. Context extraction: user-approved requirements, explicit specs, approved tests, general technical invariants, then observed code/behavior, then AI hypotheses. Conflicts require user confirmation; source code describes current behavior, not necessarily correct behavior. Optional read-only repo context: README, PRD, routes, tests, API schemas, relevant Git diff. Exclude secrets/env files and private customer content from model payloads by default.
2. Bounded application discovery: observed links, accessibility tree/DOM, forms and safe actions; graph of page/dialog/auth states, semantic elements, transitions, prerequisites, observable variables and covered/uncovered workflows. No invented routes or unauthorized mutations. Budget/time/action limits, stop on uncertainty, revalidate cached selectors against live semantic identity.
3. Foreman plans risk-prioritized checks with grounded oracles. User approves expectations and state changes. Inferred business expectations stay hypotheses until approved. Preserve currently working declared-check fallback if model unavailable.
4. Restricted Pydantic DSL: typed operations capture, navigate, click, fill, wait for ready, assert, compare, bounded numeric/relational expressions; preconditions, postconditions, state/persistence, negative/boundary and metamorphic checks. Validate types, scope, locator identity, timeouts and oracle provenance before interpreting. No eval or arbitrary AI-generated JavaScript/Python. Example: cart subtotal = captured unit price × quantity, rather than merely checking cart navigation.
5. Deterministic Playwright execution with fresh contexts, declared timeouts, actionability/auto-retrying assertions, explicit test data reset where needed, evidence and actual action logs. LLM only for discovery/planning/classification or visual hypotheses; don't ask it to compute measurable facts.
6. Inspector verifies prerequisites, valid expected behavior, current evidence, repeatability with independent run/reset, and failure class. Matching failures alone are insufficient if oracle unsupported. Confirmed, suspected/UX observation, inconclusive, blocked and infrastructure failure stay separate. No reporting expected login gate, transient loading, unrelated analytics failure or subjective color as confirmed defect. Never change assertion silently to make a test pass.
7. Issue lifecycle: fingerprint based on violated oracle, workflow, semantic element and symptom; retain first seen, last verified, revision, oracle version, evidence IDs. New/open/resolved/reopened; not retested is unverified for current run. Successful equivalent retest marks resolved; old evidence never counts as fresh proof. Git SHA/file/page fingerprints and requirement versions invalidate caches; handle uncommitted changes and unavailable revision explicitly.
8. Evidence and repair handoff: current screenshots, measurements, expected/observed, attempts, reproduction steps, affected flow, severity grounded in impact, root-cause hypothesis labeled, trace and portable Playwright reproduction where implemented. Redact credentials/tokens; export Markdown and optional script. User fixes externally and retests. No automatic repairs in core MVP.

## 11. Findings, reports and history

Contextual inspector supports finding list/details, activity and actual available browser/console/network logs. Show unique ID, role, page, severity, classification, expected/observed, proof from attempts, status, last verified build/run, reproducibility and copy/export actions. Retest uses authorized new run. Reports show executed/passed/failed/inconclusive/blocked checks, confirmed defects, tested workflows, untested scope, elapsed time and actual model usage if available. Verdicts: inspected/no confirmed blockers found in tested scope; further inspection required; release blockers detected; incomplete. Never certify bug-free. History preserves reports and evidence; search/filter by project/run/status. Distinguish replay from fresh inspection, and current observations from prior findings. Report visuals use automotive service-sheet language without obscuring engineering details.

## 12. Desktop packaging, security and distribution

Keep existing Electron application if present; audit current packaging and only implement missing work. Electron Forge, PyInstaller one-directory Python backend, bundled Chromium or managed first-run installation with progress/retry. Windows x64 first. Electron starts backend on available loopback port, waits for authenticated health/readiness, passes dynamic endpoint/token via restricted preload/IPC, and cleans up backend/Chromium process tree on close or crash. Store SQLite, evidence, reports and settings in OS app-data; support migrations and local export/delete. OS-backed secure credentials, fail safely if secure storage unavailable. No mandatory provider or cloud account.

Electron context isolation and sandbox enabled; renderer Node integration disabled; strict CSP/navigation rules and IPC allowlist. Local API bind loopback only, per-session auth, strict origin checks, WebSocket auth, no token in logs/URL leakage. Validate approved targets, redirects and browser requests; prevent unauthorized access to other local services, private networks or files; enforce safe action policy and explicit approval for mutations. Local browsing can still send network requests; document hosted model disclosure and restrict model context. Avoid claiming offline privacy for hosted inference. Preserve existing permissions and review security tests before expanding targets. No unrestricted permission bypass, arbitrary shell command or source writes. Browser-connected mode requires explicit local pairing; standalone demo has no access to localhost without authorized runner connection.

GitHub Actions builds installer and release artifacts; document code signing and unsigned Windows warnings, bundled licence notices, checksums and installation/uninstall. Test clean Windows machine with no Python/Node/Playwright development runtimes, backend startup and failure recovery, local job, report and retest. macOS/Linux later. Do not claim packaged distribution verified before clean-machine testing.

Settings: appearance, playground, storage, crew, optional provider/model/budget, browser, low-resource mode, notifications, animation/sound, data retention/export/delete, diagnostics, app version/updates. Default sequential browser work; reuse browser process with isolated contexts where safe; no needless Docker/Electron/browser concurrency on low-memory machines.

## 13. Implementation sequence and gates

Two independently testable tracks (visual/desktop and AI quality), with integration gates. UI is the hackathon centerpiece but must never mask testing limitations. Do not build every planned specialist or cloud integration before launch.

| Milestone | Deliverable | Verification gate |
|---|---|---|
| 0 Audit | Inventory current modules/assets/events/desktop packaging; reconcile prior docs; record baseline tests; DESIGN-SYSTEM.md, UX-FLOW.md, ASSETS.md, manifest and theme schema | PLAN.md updated with scope, dependencies and measured baseline; no speculative completion |
| 1 Prove art and movement | One small playable bay in each theme using original grid, car, Chief and Wrench, same sample event trace; establish scale/palette/depth | Recording of same check in both bays with evidence open. Edit bench in Tiled, confirm visual/routing/depth; normal laptop readable |
| 2 Desktop shell and theme | Full-window light shell, sidebar, inspector, timeline, settings; keyboard/reduced motion | No unnecessary main-page scroll at common laptop sizes; accessible selection and HTML fallback |
| 3 PixiJS replacement | Shared theme loader, map validator, layered render, movement, state projection, switching | Same run/check IDs/evidence/verdict in both; switch mid-check, reconnect, cancel, older report; one canvas/subscription; then remove Phaser |
| 4 Onboarding and projects | Garage-first setup, resume, playground picker, Chief, readiness, project/ticket/suite and tour | Fresh install walkthrough, sample broken→report→fixed retest; standalone labeled recorded visit; returning user lands on floor |
| 5 Crew and capabilities | Templates, real enabled role selection, configs and approval; specialist inspector | Changing enabled roles changes actual approved plan; inactive roles not shown working; unsupported features disabled |
| 6 AI foundations (parallel track) | Oracle DSL, context authority, discovery graph, risk planner, bounded actions | Existing deterministic tests pass; unit tests for DSL/scope, oracle provenance and ambiguous selectors; model failure fallback |
| 7 AI verification/lifecycle | Independent repeat, classification, fingerprints, current evidence, reproducible export | Corrected build no stale active finding after valid retest; no false confirmed bugs from missing preconditions; no duplicates across roles |
| 8 Artwork and polish | Full approved Old Garage, then Grand Prix; all core sprites and effects; previews from actual scenes | Idle/mid-check/evidence screenshots at laptop/phone widths; paths, hit targets, contrast, frame continuity, no fake concurrency |
| 9 Desktop release | Package/update existing Electron + Python + Chromium; secure local lifecycle; GitHub Actions Windows release | Clean-machine install, authorize localhost, run, evidence, export, retest, relaunch; no developer runtimes required |
| 10 Qualification | Independent benchmark, UX recordings and docs | Record real results, remaining gaps, installer/version, licences in PROGRESS.md; release only verified features |

## 14. QA evaluation and release criteria

Use multiple correct and deliberately broken applications (e-commerce, CRUD/task manager, authentication, dashboard, booking, chatbot) with held-out defects and negative controls. Separate deterministic baseline from hosted model runs; compare planning coverage, precision, recall, reproducibility, cost and latency. Test stale issue regression, uncertain oracle, intentional design, transient loading, blocked authentication, duplicate symptoms and infrastructure failure. Use external research benchmarks where compatible and verified. Proposed targets, not achieved: precision ≥95%, recall ≥85%, supporting evidence for all confirmed findings, independent reproducibility for confirmed functional defects, zero resolved issues re-reported as active after successful equivalent retest, duplicates <5%, basic inspection <5 minutes, model cost <$0.50. Report sample sizes and actual measurements; no competitor superiority claim without comparable evaluation.

Release acceptance: both original pixel-art themes pass same live/demo scenario; app feels native and light with cohesive brand; onboarding and supported crew configuration work; current deterministic checks, independent verification, authorization, event replay, report export preserved; no hidden model calls on theme switch/replay; backend states match animations; accessible selection and reduced-motion/fallback; current findings distinguish uncertainties and history; assets licensed and documented; installer proven on clean machine or explicitly marked unverified.

## 15. Instructions to Codex

Start by auditing the current repo rather than implementing blindly. Treat the 9 December PixiJS decision as authoritative. Keep existing security, deterministic runner, IDs, reports and event history. Update PLAN.md with milestones and decisions, PROGRESS.md only with actual tests/results, ASSETS.md and manifest with missing artwork. Implement small reviewable increments; use placeholders only while awaiting supplied original assets. Prioritize milestone 1's two-bay recording and original light desktop shell, then onboarding/crew and live integration. Run builds/type checks/tests at each gate. Do not fabricate UI actions, agent concurrency, benchmark results or unsupported feature availability. Stop adding optional scope until the two launch playgrounds and reliable local QA flow are excellent.
