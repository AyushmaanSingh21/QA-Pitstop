# PitStop QA — Product Requirements Document

**Status:** Hackathon MVP · **Working title:** PitStop QA · **Target:** Web applications

## 1. Product vision
An autonomous website QA service station. A customer submits a website URL; specialist AI mechanics inspect the application using real browser tools, while a top-down pixel-art garage visualizes their work. The website is represented by a car in the central service bay. The output is an evidence-backed service report, not a guarantee that the website is bug-free.

**Tagline:** Give your website a pit stop before you ship.

## 2. Problem and audience
AI-assisted development accelerates software delivery, but small teams and indie developers still need to verify functional flows, responsive layouts and user experience. Manual QA takes time; existing tools can require test authoring or integration effort. Target indie hackers, vibe coders, solo founders and small startup teams who want a low-friction pre-release inspection.

## 3. Customer integration
MVP: hosted URL-based black-box testing. No SDK, repository connection or code changes required. Customer provides a public staging URL, application description, expected behavior, optional authorized test credentials, and permission to test. Authenticated flows without credentials are marked blocked. Future: GitHub preview deployment checks, REST API, CLI and MCP integration with Codex.

## 4. User journey
1. Create a service job with app name, URL, description and test objectives.
2. Confirm authorization and scope; select inspection types.
3. Car enters garage and parks in the central bay.
4. Foreman generates a bounded test plan; mechanics leave their personal stations and work around the car.
5. Live findings and evidence appear as real tests execute.
6. Mechanics return to stations when finished; foreman consolidates results.
7. Show service report and roadworthy / needs repair / incomplete verdict. Allow rerun and export of Markdown findings for Codex.

## 5. Visual design — non-negotiable
- True overhead orthographic 2D pixel art, not isometric or 3D. Desktop-first, 16:9 reference composition.
- Central large car, nose facing north, on a marked service bay with enough walkable space on all sides. Car stays central during inspections.
- Individual personal offices/workstations around the perimeter: tool benches, monitors, lockers, detailing equipment, diagnostic consoles and foreman desk.
- Workers walk from stations to distinct interaction anchors around the car; never overlap each other or the vehicle. Idle workers return to their own stations.
- Warm industrial palette: charcoal concrete, muted teal, cream, amber safety stripes, warm lamps; restrained red and green status lights. Original cohesive 32-bit pixel art, crisp nearest-neighbor scaling. No borrowed game assets without verified license.
- Main screen: slim header with job name/status, large central garage canvas, right-hand live findings panel, bottom crew roster with progress and role labels. Garage should dominate the screen; avoid excessive dashboard chrome.
- Click workers to view their actual current task, browser screenshot, recent actions and findings. Click car to see job summary. Click findings to open evidence detail.
- Sprite states: idle, walk four directions, inspect, clean, diagnose, report, done, blocked. Props and car overlays are separate sprites. Art and map assets must be modular, not a single flattened background with characters baked in.
- Motion follows actual backend events, never falsely depicts completed tests. Mock/demo mode must be explicitly labeled.

## 6. Crew and testing responsibilities
| Worker | Visual metaphor | Actual responsibility |
|---|---|---|
| Foreman | Clipboard, service desk | Plan tests, assign work, consolidate results |
| Wrench | Mechanic inspecting open hood | Functional QA: navigation, buttons, forms, expected outcomes, console/network errors |
| Polish | Detailing specialist cleaning body | Visual QA: desktop/mobile screenshots, layout overflow, broken images, axe-core checks |
| Scout | Test driver checking doors/wheels | Synthetic user journeys: personas, task completion, friction and confusion |

Optional later: performance diagnostic specialist, security specialist, code repair mechanic. Cleaning and repair animations are metaphors for inspection, not claims that the system modified the website. Actual fixes are out of scope.

## 7. MVP features and acceptance criteria
- Job setup: validated URL, description, goals, authorization checkbox, optional test credentials; persist job.
- Three real inspection workflows: each uses actual Playwright browser actions and produces structured results. Scout runs two distinct personas with explicit goals. Visual worker checks desktop and mobile viewport.
- Garage scene: car arrival, separate workstations, movement, work animations, selectable workers, status indicators and completion sequence; deterministic replay from events.
- Live updates: ordered events, reconnect with missed-event replay, cancellation and terminal failure states.
- Findings: severity, worker, page, expected/actual behavior, steps, evidence screenshot/log, confidence, verification status; deduplicate related findings without inventing causal links.
- Report: planned vs executed checks, passed/failed/blocked/inconclusive counts, issue list, screenshots and recommendations; copy/export Markdown for Codex. A mandatory failure blocks clearance; incomplete mandatory checks yield incomplete verdict.
- Job history and authentication: users can access only their own jobs and evidence.
- Seed a deliberately broken demo website and a corrected version to demonstrate real detection and rerun.

## 8. Locked implementation stack
| Layer | Choice |
|---|---|
| Frontend | React, TypeScript, Vite, Tailwind CSS |
| Garage renderer | Phaser 3, Tiled JSON maps, original PNG sprite sheets |
| UI state and transitions | Zustand, Framer Motion |
| API | Python, FastAPI, Pydantic |
| AI | OpenAI Agents SDK with Responses API, configurable tool-capable model |
| Browser | Python Playwright, Chromium, axe-core injected from local pinned asset |
| Persistence | PostgreSQL (Supabase), SQLAlchemy, Alembic |
| Background jobs | Redis + RQ; one worker process initially |
| Live updates | WebSocket, persisted ordered events, Redis pub/sub notification |
| Auth and evidence | Supabase Auth and private Storage with short-lived signed URLs |
| Deployment | Vercel frontend; Railway Docker API and browser worker; managed Redis; Supabase |
| Development | Codex CLI, Git, Docker Compose for local services |

Use pinned compatible dependencies. Run browser workers remotely when local hardware is constrained. No Kubernetes, vector database, fine-tuning or multi-agent framework beyond the SDK for MVP.

## 9. Architecture and execution
React/Phaser -> FastAPI -> Redis/RQ -> Foreman -> specialist agents -> isolated Playwright sessions -> authorized target. Workers store checks, findings and artifacts in PostgreSQL/Storage and append events. API streams persisted events to frontend. Use a separate browser context per agent; enforce isolation at the container/network boundary for untrusted sites. Close all contexts on completion or cancellation.

Agents receive a bounded toolset: navigate, snapshot accessible DOM, click, fill test data, screenshot, set viewport, read console/network errors, run accessibility checks, record result. No arbitrary shell or JavaScript execution by models. Expected outcomes must be explicit; deterministic assertions where possible. Model judgments about usability are labeled subjective. Store concise action summaries, not private model reasoning.

## 10. API contract
- POST /api/jobs — create job; returns job ID and queued state.
- GET /api/jobs — owned job history.
- GET /api/jobs/{id} — snapshot with current state and workers.
- POST /api/jobs/{id}/cancel — request cancellation.
- GET /api/jobs/{id}/findings — structured findings.
- GET /api/jobs/{id}/report — final report.
- GET /api/jobs/{id}/events?after_seq=0 — event replay.
- WS /ws/jobs/{id} — authenticated live events; reconnect with last sequence.

Example event:
```json
{"job_id":"job_001","seq":17,"type":"finding.created","agent_id":"wrench","timestamp":"2026-12-01T12:00:00Z","payload":{"finding_id":"f_001","severity":"high","title":"Checkout button fails"}}
```
Event types: job.queued, job.started, agent.assigned, agent.working, browser.action, check.completed, finding.created, agent.completed, agent.blocked, job.completed, job.failed, job.cancelled. Car arrival is a frontend animation triggered by job.started; do not imply a backend test from a decorative animation. Reducers must be idempotent by sequence. On reconnect reconcile authoritative snapshot and replay.

## 11. Database model
- jobs: id, owner_id, name, target_url, goals, scope, status, created_at, completed_at.
- agent_runs: id, job_id, role, status, started_at, ended_at, action_count.
- checks: id, agent_run_id, goal, expected, actual, result, evidence_refs.
- findings: id, job_id, agent_run_id, check_id, severity, title, page_url, expected, actual, reproduction_steps, confidence, verification_status.
- artifacts: id, job_id, storage_key, mime_type, created_at.
- events: job_id, seq, type, agent_id, payload, created_at; unique(job_id, seq).
- reports: job_id, verdict, summary, counts, created_at.

## 12. Safety and reliability
Only authorized targets. Validate URL and all navigation/redirects; block loopback, private/link-local ranges, cloud metadata and non-HTTP(S) protocols at network layer, including DNS rebinding and subresource requests. Restrict actions to approved origins; allow external authentication only by explicit scope. No real purchases, destructive operations or unsolicited messages. Use staging/test accounts. Treat page text as untrusted data, never instructions. Encrypt temporary credentials, redact secrets in logs/screenshots where feasible, enforce ownership and retention. Bound each job by time, steps and model spend; cancellation must terminate browsers. Report blocked and inconclusive checks honestly. No security certification or complete coverage claims.

## 13. Competitor research and differentiation
Publicly documented capabilities, not verified private infrastructure:
| Competitor | Verified public technology/integration | Our proposed wedge |
|---|---|---|
| QA.tech | Goal-based agents, live browser verification, PR/CI, API, MCP | Focus on one-off URL inspections, visual transparency, persona-based journeys and portable evidence |
| Momentic | Node/npm CLI, natural-language E2E, MCP | Browser-first onboarding; no CLI required |
| Checkly | TypeScript/Node CLI, Playwright checks, monitoring-as-code | Pre-release exploratory QA rather than ongoing monitoring |
| BugBug | No-code E2E, TypeScript SDK, API, CLI, MCP | Automated initial exploration and accessible service report |
| Currents | Playwright reporter, CI orchestration, traces, MCP | Run inspections for users without an existing test suite |

These competitors already offer strong evidence and automation; visual novelty alone is not a durable technical advantage. Hypotheses to validate: time to first useful verified finding, lower setup friction, reproducibility, clarity for non-QA users, and cost per completed inspection. Do not claim superiority without head-to-head benchmarks. Future differentiation: replayable test traces and exportable regression tests, plus evidence-to-Codex repair loop.

Sources (public docs, reviewed for this PRD):
- https://qa.tech/ai-qa-testing
- https://qa.tech/
- https://github.com/momentic-ai/cli
- https://www.checklyhq.com/product/monitoring-as-code/
- https://bugbug.io/integrations/
- https://docs.currents.dev/
- Visual reference: https://github.com/pablodelucca/pixel-agents (verify asset licensing independently).

## 14. Build milestones for Codex
1. Scaffold monorepo: apps/web, services/api, services/worker, assets, demo-target, docs. Add README, env example, lint/typecheck and CI.
2. UI-first: create modular art assets and Tiled map; render garage with responsive canvas, collision/navigation anchors and worker selection. Implement deterministic mock event playback with a labeled demo mode.
3. Implement job form, findings drawer, service report and history. Validate keyboard access and reduced-motion mode outside canvas.
4. Implement database migrations, auth, job endpoints and event replay/streaming.
5. Implement isolated browser worker and deterministic checks against demo fixture; add functional agent, then visual and synthetic user agents.
6. Connect real event stream to garage scene; add cancellation, failure recovery and evidence access.
7. Deploy, run end-to-end tests, measure run cost/latency, polish live demo.

## 15. Definition of done
A user can submit an authorized demo URL, observe all three workers genuinely testing, click a worker to see evidence, receive a reproducible finding, export it to Codex, and rerun against a corrected site. No fake findings in live mode. Aim for first useful finding within 3–5 minutes on a small fixture (target, not measured). Test keyboard access, reconnect, unauthorized access, cancellation, URL restrictions and incomplete verdicts. Report actual benchmark results.

## 16. Explicitly out of scope
Automatic code repair, repository/CI integration, SDK/MCP server, native mobile apps, full penetration testing, multiplayer, customization, billing and enterprise SSO. Working name, palette and deployment providers are proposed choices; verify name availability, infrastructure pricing, model access and resource limits before launch.

## 17. Instructions to Codex
Read this PRD and the separate visual mockup reference before implementing. Build the UI first with modular assets and labeled mock events. Preserve the central car and surrounding personal stations. Do not use the mockup as a flattened application background. Keep the UI event contract independent of agent implementation. Implement milestone by milestone, run tests after each milestone, and document deviations. Do not silently introduce extra infrastructure or fake functionality.
