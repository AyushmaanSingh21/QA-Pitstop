# From ticket to verdict

```mermaid
flowchart LR
  E[Electron main] -->|paired loopback session| F[FastAPI]
  R[React intake] -->|approved suite| F
  F --> C[Crew Chief and specialist plan]
  C --> P[Playwright Chromium]
  P --> V[Deterministic assertions and fresh-context replay]
  V --> L[SQLite event ledger and local evidence]
  L -->|snapshot and ordered WebSocket events| G[React inspector and PixiJS garage]
  L --> H[Report and repair handoff]
```

A target URL selects the car. The roster selects the checks. Wrench handles functional assertions, Polish checks presentation and accessibility, Scout follows declared journeys, and Locksmith handles supported full-check-up checks. The two bays share the same results. The standalone sample plays a scripted visit. Local mode launches Chromium against the authorized application.

“AI discovers. Deterministic logic verifies.” describes the design boundary. The baseline runs without a model. Optional hosted planning reorders checks. The BYOK crew can propose bounded work through its tool protocol. Assertions still require approved scope and evidence. A failed state-changing check needs an equivalent starting state for confirmation. Static code observations have a different provenance from browser replays.

Read [service endpoints](../pitstop/service.py), [supervisor](../pitstop/supervisor.py), [ledger](../pitstop/ledger.py), [crew design](agent-orchestration-plan.md) and [desktop lifecycle](../desktop/main.cjs).
