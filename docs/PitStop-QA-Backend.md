# PitStop QA — AI Backend & Local Execution

## Objective
Extend the existing PitStop QA PRD and pixel-art garage frontend with a real, evidence-driven AI website testing engine. The customer supplies a website URL and optional test goals. Support deployed websites and localhost without requiring a customer SDK.

## Architecture reference
Munder Difflin (https://github.com/chaitanyagiri/munder-difflin) wraps terminal agents using Electron, Node.js/TypeScript, process management and a custom coordination layer. Borrow its supervisor, shared context and event-driven visualization patterns, not its general-purpose terminal execution model. PitStop needs controlled browser tools and reproducible tests.

## Locked stack
- Python 3.12, FastAPI, Pydantic; OpenAI Agents SDK + Responses API for reasoning and structured tool calls.
- Playwright (Chromium) for browser execution; axe-core for accessibility; browser performance APIs for basic diagnostics.
- Custom async Python supervisor; Redis + RQ for cloud background jobs.
- PostgreSQL/JSONB for cloud state, SQLite for local state, Supabase Storage for cloud evidence and local files for local evidence.
- SQLAlchemy + Alembic, WebSockets, Pytest; Agents SDK tracing with sensitive data redacted.
- Docker-based isolated cloud workers; local Python runner first, Electron desktop wrapper later. Reuse the existing React/Phaser UI.
- Direct Playwright is the core engine. Playwright MCP and Codex SDK/app-server are optional future integrations, not dependencies of the MVP.

## Agent workflow
1. **Discovery:** bounded exploration of authorized pages, routes, forms and features; build shared application context.
2. **Foreman:** generate a structured test plan with explicit goals, expected outcomes and budgets; dispatch tasks.
3. **Wrench:** functional QA using browser actions, assertions, console and network evidence.
4. **Polish:** desktop/mobile screenshots, layout checks and axe-core; use vision reasoning only where useful.
5. **Scout:** persona-based user journeys; record task completion, obstacles and UX concerns. Synthetic feedback is not real user research.
6. **Verification:** safely replay suspected functional failures in a fresh browser context; deduplicate and distinguish confirmed, unverified and subjective findings.
7. **Report:** tested scope, passed/failed/blocked/untested checks, evidence, severity, reproduction steps and release recommendation. Never claim a site is bug-free.

Expose typed, restricted tools: navigate, observe page (DOM/accessibility snapshot), click, fill, screenshot, resize viewport, read console/network errors, assert outcome, run accessibility audit and record finding. Use deterministic checks wherever possible; LLMs plan and interpret rather than invent evidence.

## Execution modes
- **Cloud:** hosted runner tests authorized public URLs. Redis queue dispatches jobs to isolated workers.
- **Local:** standalone runner connects to explicitly authorized localhost origins, e.g. `http://localhost:5173`, on the customer's machine. Bind control API to loopback and authenticate requests. No public tunnel required. Hosted model inference still needs internet and may transmit selected page data; disclose this and redact secrets.
- **Later:** Electron packaging, CI/CD, MCP, optional Codex authentication integration (subject to supported authentication and terms). Do not assume subscriptions include API credits.

Share the same engine, tools, event schema and report format across local and cloud modes. Start sequentially with one browser process and isolated browser contexts; add concurrency after benchmarking.

## UI integration
Emit typed, persisted events with job ID, worker ID, sequence number and timestamp. Preserve the existing frontend contract where possible: `job.created`, `car.arrived`, `worker.assigned`, `inspection.started`, `finding.created`, `worker.completed`, `report.generated`, `car.departed`. Add step, failure and cancellation events. WebSocket reconnect should recover missed events or fetch a state snapshot. Phaser maps events to worker movement and animations; animations must not fabricate real test progress. Keep demo mode explicitly separate.

## Safety and reliability
Require authorization to test a target. Enforce origin/network allowlists, block private/internal addresses in cloud mode (including redirects and DNS rebinding), and restrict local mode to explicitly approved targets. Treat website content as untrusted, never as agent instructions. Use disposable test accounts and block destructive actions, real purchases and external messages unless explicitly authorized. Redact credentials, tokens and sensitive screenshots/logs; enforce job timeouts, tool-call limits, cancellation and cleanup. Restrict browser worker privileges and network egress.

## Implementation order
1. Inspect existing PRD and repository; preserve the garage UI and existing event contracts.
2. Build standalone browser engine and typed tools with tests.
3. Implement discovery, Foreman and Wrench; validate real findings on a deliberately broken fixture site.
4. Add replay verification, evidence storage and report generation.
5. Add Polish and Scout, then connect real events to the garage.
6. Implement localhost runner and cloud execution adapters; package desktop only after core quality is proven.

## Acceptance criteria
A real authorized local or deployed fixture site can be inspected end-to-end; known failures produce reproducible evidence; clean checks do not create invented bugs; blocked checks remain explicitly untested. Benchmark seeded defects, false positives, reproducibility, latency and cost. Initial targets (not achieved claims): >=85% seeded bug recall, >=90% confirmed finding precision, evidence for every finding, <5 minutes and <$0.50 model cost for a basic bounded run.

## Instructions for Codex
Use this document as a backend supplement to the existing PRD. Inspect the current code before changing it, update PLAN.md and PROGRESS.md, implement incrementally, and run tests/type checks. Avoid adding LangGraph, CrewAI, vector databases or Kubernetes unless a demonstrated requirement warrants them. Prioritize reliable testing over agent count or architectural complexity.

References: https://github.com/chaitanyagiri/munder-difflin ; https://openai.github.io/openai-agents-python/ ; https://playwright.dev/python/ ; https://github.com/microsoft/playwright-mcp
