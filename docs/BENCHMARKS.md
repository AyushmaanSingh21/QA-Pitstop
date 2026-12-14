# Submission benchmarks

Windows development machine, checkout `fc9b95d`, 14 December 2026. Each number is one fixture invocation from the pytest suite. Timings include local execution and can vary with machine load.

| Fixture | Outcome | Seconds |
|---|---|---:|
| Vibe Shop broken | 25 failed (16 browser defects confirmed, nine code findings), two inconclusive, three passed | 126.345 |
| Vibe Shop corrected | All 30 passed, zero reported failures | 51.073 |
| Storefront broken | Four passed; delivery button, 375px overflow and image alternative independently confirmed | 12.471 |
| Storefront corrected | Seven passed, zero findings | 5.704 |
| Booking incorrect quote | One failed, three passed, one inconclusive | 3.409 |
| Booking corrected quote | Four passed, one inconclusive | 2.985 |
| Booking pending operand | One blocked, three passed, one inconclusive | 3.618 |

The [catalogue test](../backend_tests/test_catalogue.py) compares check IDs, verification class, report readiness and sanitization against ground truth. A code observation has different evidence from a reproduced browser failure. The corrected control produced zero false failures on this fixture. These apps and expected defects are known in advance. No deployed-site accuracy estimate or live-model quality comparison follows from them.

Reproduce the booking benchmark with `uv run --locked --extra ai python -m pytest backend_tests/test_booking.py -q -s`. The desktop quick start runs the supplied storefront. Prior storefront measurements recorded three confirmed seeds in 10.556 s and seven corrected checks with no findings in 4.621 s. [Dated measurements](../PROGRESS.md). Deterministic evaluations require no provider calls. Hosted cost and latency remain unmeasured.

## Additional fixture observations

Sanitized outputs for task-board, account, dashboard, chat and arithmetic regression variants. Times are seconds.

```text
dsl correct stateless_fixture 4.224 passed after = 2; expected equals 2; subtotal = 2501.00; expected equals 2501.00.
dsl broken stateless_fixture 4.982 failed after = 2; expected equals 2; subtotal = 1250.50; expected equals 2501.00 (violated).
dsl broken unknown 4.27 inconclusive after = 2; expected equals 2; subtotal = 1250.50; expected equals 2501.00 (violated). Equivalent initial application state was not declared; confirmation withheld.
dsl renamed stateless_fixture 4.1 blocked Oracle prerequisite unavailable: increase was missing, duplicated or hidden.
task board renamed 3.405 {'passed': 3, 'failed': 0, 'blocked': 1, 'inconclusive': 1, 'not_applicable': 0, 'untested': 0}
account broken 8.393 {'passed': 3, 'failed': 1, 'blocked': 0, 'inconclusive': 1, 'not_applicable': 0, 'untested': 0}
dashboard broken 4.01 {'passed': 3, 'failed': 1, 'blocked': 0, 'inconclusive': 1, 'not_applicable': 0, 'untested': 0}
chat broken 8.036 {'passed': 3, 'failed': 1, 'blocked': 0, 'inconclusive': 1, 'not_applicable': 0, 'untested': 0}
account corrected 3.734 {'passed': 4, 'failed': 0, 'blocked': 0, 'inconclusive': 1, 'not_applicable': 0, 'untested': 0}
dashboard corrected 3.4 {'passed': 4, 'failed': 0, 'blocked': 0, 'inconclusive': 1, 'not_applicable': 0, 'untested': 0}
chat corrected 3.944 {'passed': 4, 'failed': 0, 'blocked': 0, 'inconclusive': 1, 'not_applicable': 0, 'untested': 0}
```
