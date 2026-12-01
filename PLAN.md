# PitStop QA implementation plan

## Backend sequence

The existing React/Phaser workspace replays a complete synthetic timeline from `src/inspection/model.ts`. Zustand stores simulated jobs in local storage. The renderer, progress calculation and report currently assume that every check has a boolean result. A real runner needs an ordered event source, evidence references and explicit blocked, inconclusive and untested outcomes.

| Increment | Implementation and acceptance |
| --- | --- |
| Local engine | Run one Chromium process per job. Use isolated contexts, a declared local origin, bounded observation and explicit expected outcomes. Exercise both versions of the fixture. |
| Verification | Repeat failures with the same inputs in a fresh context. Record both observations, evidence and verification status. Distinguish a missing prerequisite or interrupted run from a confirmed defect. |
| Specialists and planning | Foreman dispatches a bounded plan. Wrench tests a declared interaction, Polish checks viewports and accessibility, and Scout checks two declared navigation goals. Optional model planning can prioritize checks within the selected scope. |
| Local service and garage | Persist job events in SQLite, store evidence locally, authenticate the loopback API and replay missed events. Feed the existing garage from recorded events. Keep demo playback available independently. |
| Quality gate | Benchmark seeded recall, confirmed precision, repeatability, elapsed time and model usage. Document the fixture population and limits. |
| Cloud increment | Move the same contracts to PostgreSQL/Alembic, Redis/RQ and private Supabase artifacts. Verify owner isolation, cancellation, network-level egress enforcement and recovery before exposing public URL execution. |

Run the local sequence before adding worker concurrency. Use a single async Python supervisor and the Agents SDK for optional model reasoning. Desktop packaging, MCP and CI product integrations follow the engine benchmarks.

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

