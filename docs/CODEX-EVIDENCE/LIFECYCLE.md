# Lifecycle evidence

Stage names below follow the provisional challenge mapping supplied by the owner. Exact workshop terminology awaits confirmation. See the [prompt log](PROMPT-LOG.md) and [recorded models](MODEL-STRATEGY.md) for attribution boundaries.

| Stage | Codex work, human decision and inspectable outcome |
|---|---|
| Understand | Inspect the implementation against owner-supplied PRDs. [PLAN.md](../../PLAN.md) distinguishes live execution from the recorded demo. |
| Plan | Sequence renderer and runner milestones independently so art review cannot block verification work. [Master plan](../PitStop-QA-Master-Plan.md) |
| Design | Use screenshot feedback to revise recruitment, service intake and evidence navigation. [Before and after](../DESIGN-JOURNEY.md) |
| Build | Implement the approved roster and wire the full check-up, BYOK crew and repair handoff. [Implementation commit](https://github.com/AyushmaanSingh21/QA-Pitstop/commit/7cfb861) |
| Test | Exercise seeded broken and corrected applications in real Chromium. [Benchmark methods](../BENCHMARKS.md) |
| Debug | Fix the missing Locksmith sidebar entry and serve sized icons through the desktop protocol. Inspect commits `fc9b95d` and `8852dee`. |
| Review and Ship | Review origin authorization, local evidence access and packaging. [Security](../../SECURITY.md) and [release gates](../../SUBMISSION-CHECKLIST.md) |
| Automate | Run browser and backend regression suites and drive unpacked and installed application smoke checks through [CI workflows](../../.github/workflows). |

## Two decisions judges can verify

**From a reported defect to a repair handoff.** A mismatch alone is insufficient. The storefront test declares the expected heading after a delivery-button click. A new browser context repeats the action and records the second observation before the failure appears as confirmed. The current [report](screenshots/report.png) lists three failures. The corrected fixture passed all seven checks. The [supervisor](../../pitstop/supervisor.py) and [fixture test](../../backend_tests/test_engine.py) show how the team made false-positive handling executable.

**From a screen complaint to a release gate.** The owner asked why the garage still looked unchanged. Screenshot review led to dedicated intake, crew and evidence views. Desktop packaging introduced another failure mode: a passing web build cannot show that packaged Chromium, IPC and exported artifacts work. The [desktop smoke test](../../desktop/smoke.mjs) drives the packaged app from setup through real inspection and reruns the exported suite. The later artifact-storage failure is recorded separately from the application checks.
