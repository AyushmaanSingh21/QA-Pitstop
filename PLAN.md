# PitStop QA implementation plan

**Current direction (13 December 2026):** [agent orchestration and vibe-coder checks plan](docs/agent-orchestration-plan.md). It covers BYOK models, a gated agent runtime, permission tiers, the security and reliability check catalogue, and milestones M0–M7.

## Active roadmap ? 11 December 2026

The [master specification](docs/PitStop-QA-Master-Plan.md) governs current delivery. The earlier V2 and backend sequences below describe the engineering baseline. The original PRD's hosted architecture and Phaser choice are historical. Local desktop execution and PixiJS 8.23.0 are the launch path.

| Area | Audit and decision |
|---|---|
| Room | `src/garage/scene.ts` already loads PixiJS textures, caches tile layers, depth-sorts furniture and animates selectable actors. `floorMap.ts` routes over the Tiled collision layer. Both shipped maps are 32?18 at 16px. Keep these runnable through production art review. The 960?540 painted room and 32?40 sheets in the old asset guide describe earlier art. |
| Shell | Desktop 0.2.3 opens the recorded garage with a collapsible crew sidebar. Selecting a mechanic, finding or report opens a context dock beside the floor. Service intake pairs a loopback target. Saved projects and resuming a live ticket on desktop launch belong to M4. |
| Events | SQLite, authenticated REST/WebSocket replay and independent verification already exist. Scene activity currently consults first assignment/completion and whether working ever occurred. Add stable check/attempt associations and project latest observations for successive checks before adding work effects. Preserve old ledgers. |
| Crew | Display Crew Chief while retaining stored ID foreman. Role presets and proposed scopes in the permission plan require actual server-side plan filtering and review. A costume change affects presentation only. |
| Engine | Preserve declared actions, bounded route discovery, product and typed oracles, issue drift history and portable oracle reproductions. Hosted prioritization is optional. Semantic state discovery, broader planner evaluation and opt-in redacted project context remain open. |
| Distribution | The Windows 0.2.3 candidate passed unpacked and fresh-install inspection, export, replay and uninstall checks with the PixiJS garage. Signing and the repaired-build customer journey remain release gates. |

### Delivery gates

1. **Audit and artist handoff (M0).** Use [design tokens](DESIGN-SYSTEM.md), [customer flow](UX-FLOW.md), [art direction](ASSETS.md), [production inventory](docs/workshops/asset-manifest.json) and [workshop schema](docs/workshops/workshop.schema.json). The two JSON theme files are handoff specifications. Existing assets remain under their existing paths.
2. **Two-bay proof (M1).** Record the same sample check and evidence in both current rooms. Test a tile edit against walkability, visual alignment, occlusion and slot collisions. Approve scale at laptop size before requesting the full asset batch.
3. **Light shell (M2).** Build a window-sized workspace, collapsible navigation and one accessible context dock. Verify keyboard, narrow viewport, graphics failure and reduced motion.
4. **Renderer parity (M3).** Extend the existing loader to consume approved manifests, validate geometry and anchors, handle successive attempts, cancel and reconnect. Confirm identical ticket, checks, evidence and verdict after a mid-check theme switch.
5. **Projects and setup (M4).** Follow the seven stages in UX-FLOW.md. Persist drafts and preferences separately. Qualify real seeded sample and repaired retest on a fresh installation.
6. **Mechanics (M5).** Recruit and configure only implemented checks. Verify roster changes affect future approved tickets and preserve historic ownership.
7. **Parallel engine work (M6?7).** Ground new assertions in approved requirements, record reset conditions and classify uncertain results. Check precision, stale issues and replay on held-out variants before expanding autonomy.
8. **Art integration (M8).** Integrate approved Old Garage first, then Grand Prix. Require layered editable sources, permission records and screenshots in idle, active and evidence states.
9. **Release and qualification (M9?10).** Verify Windows install, launch, local target, evidence, export, corrected build, relaunch and uninstall. Compare planner modes and report actual costs only on measured runs.

The reference renderer separates tile layers from collision and named spawn metadata. Its theme registry and office floor provide examples of keeping scenery separate from agent state. PitStop uses its existing Pixi host and Tiled loader for these responsibilities. The 14 screenshots map setup, template selection and the worker panel to concrete interactions in [the screen-by-screen review](DESKTOP-EXPERIENCE-PLAN.md). [Reference renderer](https://github.com/HarnessMD/munder-difflin/blob/2108cc7d71778a271b466b8ba57615445a145263/src/renderer/src/scene/office/TiledMapRenderer.ts) ? [Reference routing](https://github.com/HarnessMD/munder-difflin/blob/2108cc7d71778a271b466b8ba57615445a145263/src/renderer/src/scene/office/pathfinding.ts) ? [First-hour flow](https://munderdiffl.in/blog/your-first-hour-with-munder-difflin/)

## V2 audit and release sequence

Desktop and QA-engine milestones have independent acceptance gates. V2 takes precedence over the historical cloud roadmap below.

| Track | Existing implementation | Increment and verification |
| --- | --- | --- |
| Engine 1 | Discovery counts controls. Foreman orders predefined IDs. Wrench compares headings. | Add versioned, operator-grounded arithmetic assertions over identified visible values. Check ambiguity, readiness, exact decimal arithmetic, clean controls and mismatches in independent contexts. |
| Engine 2 | Scope and request budgets already live in the Playwright session. | Build a bounded graph of approved pages, semantic states and observed transitions. Track unexplored edges. Review proposed expectations and any state changes before execution. |
| Engine 3 | Inspector compares replay signatures. SQLite retains per-run observations. | Record equivalent starting data, oracle version and revision. Mark unsupported reset conditions inconclusive. Track issues across equivalent retests, retaining blocked history. Add template-based reproductions and local evidence deletion. |
| Desktop 1 | FastAPI serves the built garage, authenticates REST and WebSockets and locks its data directory. CLI currently prints a configured port. | Hand an already-bound OS-assigned loopback socket to Uvicorn. Test port reporting, authenticated readiness and exclusion of the target port independently of Electron. |
| Desktop 2 | No desktop distribution exists. | Electron main owns backend lifecycle, startup timeout and shutdown. Use application-data storage, sandboxed renderer, context isolation, CSP, narrow IPC, navigation restrictions and OS-protected optional provider credentials. |
| Desktop 3 | Development requires Python, Chromium and a frontend build. | Package PyInstaller one-directory resources, pinned Chromium, axe and garage assets. Build a Windows x64 Electron Forge installer in CI. Inventory licenses, document signing, install on a clean VM and verify a complete inspection and uninstall. |
| Evaluation | Storefront ground truth covers three declared defects. | Add a second application, hidden logic defects, clean controls, drift, blocked and transient cases. Record precision, recall, duplicate rate, evidence, time and model usage by mode. |

### Candidate status after the desktop intake review

The table above records the initial audit. The current implementation uses the existing event ledger, Playwright session scope, JSON suite contract, React garage and frozen runner for the following milestones.

| Milestone | Implemented | Remaining acceptance work |
| --- | --- | --- |
| Windows delivery | Pixel-art intake, sandboxed pairing, bundled Chromium and runner, native Markdown and replay-suite downloads | Clean Windows install, complete inspection, export and uninstall. Review licenses and sign a release candidate. |
| Application discovery | Traverse observed links to explicitly approved journey paths, persist route edges and show unavailable and unreached paths in reports | Capture semantic in-page states and flow transitions. Measure discovery coverage against held-out multi-step journeys. |
| Test design | Declare button/heading and navigation expectations in intake. Typed, versioned oracle DSL with provenance, static validation and approval display. Optional hosted Foreman reorders checks. | Foreman proposes DSL oracles grounded in requirements for approval. Author oracles in the intake form. Add membership/sorting and boundary-input operators. Evaluate the hosted planner with actual usage. |
| Independent reproduction | Fresh-context replay, declared reset condition for stateful checks, issue history with oracle drift and latest-attempt status, exportable suite, standalone Playwright script per oracle | Comparable data-state preconditions across retests, revision-aware history in the UI, evidence retention controls. |
| Context and evaluation | Explicit suite input and seeded storefront, booking, task-board, signed-out navigation, dashboard charge and chat-help fixtures | Consented read-only project context with redaction. Extend single-page fixtures to authenticated sessions, multi-step dashboards and actual conversation state. Add intermittent behavior and held-out tests. Compare planner modes over repeated runs. |

### Research decisions

- Represent operands and expected relationships explicitly. Measure oracle correctness separately from task completion. These papers and their implementation repositories motivate the contract and benchmark design. [WebTestPilot](https://arxiv.org/abs/2602.11724) · [implementation](https://github.com/code-philia/WebTestPilot) · [WebTestBench](https://arxiv.org/abs/2603.25226) · [benchmark repository](https://github.com/friedrichor/WebTestBench)
- Preserve semantic identity across retries and treat ambiguous instructions as missing prerequisites. Independent reproduction must include the initial data state. AnyPoC concerns source-code reports; the transferable idea here is independent validation. [GUI test execution](https://doi.org/10.1007/s11219-026-09767-2) · [locator healing](https://doi.org/10.1016/j.jss.2026.113157) · [AnyPoC](https://arxiv.org/abs/2604.11950)
- Separate mapping, planning and assertion operations. Vendor material informs design choices only. Use the existing ordered ledger for observed transitions. [QA Wolf](https://www.qawolf.com/blog/teaching-an-agent-to-think-like-a-tester-how-we-built-mapping-ai) · [QA.tech](https://qa.tech/ai-qa-testing) · [Momentic](https://momentic.ai/blog/how-agentic-testing-works) · [Browser Use](https://browser-use.com/posts/sota-technical-report)
- Retain Playwright actionability checks. Opt-in trace capture needs separate artifact privacy tests because traces may contain DOM and network content. [Actionability](https://playwright.dev/python/docs/actionability) · [Trace Viewer](https://playwright.dev/python/docs/trace-viewer)

## Backend sequence

The original React/Phaser workspace replays a synthetic timeline from `src/inspection/model.ts`. Zustand stores demo jobs in browser local storage. The local backend supplies a second event source to the same scene, crew roster and finding inspector. Its report distinguishes confirmed failures, blocked prerequisites, inconclusive observations and untested checks. The [backend supplement](docs/PitStop-QA-Backend.md) defines the local and cloud architecture.

| Increment | Implementation and acceptance |
| --- | --- |
| Local engine | Run one Chromium process per job. Use isolated contexts, a declared local origin, bounded observation and explicit expected outcomes. Exercise both versions of the fixture. |
| Verification | Repeat failures with the same inputs in a fresh context. Record both observations, evidence and verification status. Distinguish a missing prerequisite or interrupted run from a confirmed defect. |
| Specialists and planning | Foreman dispatches a bounded plan. Wrench tests a declared interaction, Polish checks viewports and accessibility, and Scout checks two declared navigation goals. Optional model planning can prioritize checks within the selected scope. |
| Local service and garage | Persist job events in SQLite, store evidence locally, authenticate the loopback API and replay missed events. Feed the existing garage from recorded events. Keep demo playback available independently. |
| Quality gate | Benchmark seeded recall, confirmed precision, repeatability, elapsed time and model usage. Document the fixture population and limits. |
| Cloud increment | Move the same contracts to PostgreSQL/Alembic, Redis/RQ and private Supabase artifacts. Verify owner isolation, cancellation, network-level egress enforcement and recovery before exposing public URL execution. |

Run the local sequence before adding worker concurrency. Use a single async Python supervisor and the Agents SDK for optional model reasoning. Desktop packaging, MCP and CI product integrations follow the engine benchmarks.

**Implementation status.** The local engine, repeat verification, three specialist workflows, optional Foreman adapter, authenticated API and live garage are implemented. Local tests cover both fixture variants, cancellation, restart recovery, private artifacts, origin restrictions and event replay. The quality measurements and remaining verification are in [PROGRESS.md](PROGRESS.md).

**Next increment.** Qualify a broader suite of authorized applications and run the optional hosted planner against the same deterministic baseline. Then validate cloud isolation, queue retries and tenant ownership in the proposed deployment environment. Public cloud execution, Supabase persistence, authenticated customer flows and general-purpose goal discovery remain open.

## Completed frontend foundation

Deliver a browser-local, explicitly simulated QA inspection against an example storefront. The garage is the main workspace. Service intake and history are accessible from the navigation.

| Milestone | Deliverable |
| --- | --- |
| Foundation | Pin the frontend stack and configure Vite and TypeScript. |
| Simulation | Define ordered inspection events, a pure reducer, fixtures, and local job history. |
| Garage | Compose original pixel art, animate movement along walkable routes and expose selectable crew and car. |
| Workflow | Connect job setup, findings, activity, progress, report, rerun and Markdown export. |
| Verification | Exercise the run lifecycle, keyboard controls, reduced motion, responsive layout and production build. |

## Structure

- `src/inspection/` — event contract, demonstration fixtures and state.
- `src/garage/` — Phaser scene, map geometry and React bridge.
- `src/ui/` — workspace and service workflow.
- `public/art/` — garage environment, equipment and actor sprites.
- `tests/` — simulation and interaction regression coverage.

The browser-local demo remains a regression fixture for the original experience.

