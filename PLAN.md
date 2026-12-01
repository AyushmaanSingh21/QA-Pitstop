# Phase 1 implementation plan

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

Real browser workers, site credentials, hosted accounts and backend persistence are later milestones in the PRD.

