# PitStop QA implementation plan

**Current direction (13 December 2026):** [agent orchestration and vibe-coder checks plan](docs/agent-orchestration-plan.md). It covers BYOK models, a gated agent runtime, permission tiers, the security and reliability check catalogue, and milestones M0–M7.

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

