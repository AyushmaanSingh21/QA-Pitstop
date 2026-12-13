"""The full check-up against Vibe Shop: one seeded defect per catalogue row, and a corrected twin."""
import asyncio
import json

import pytest

from pitstop.catalogue import CATALOGUE, PROJECT
from pitstop.contracts import Suite
from pitstop.fixture import FAKE_OPENAI, FAKE_STRIPE, write_vibe_project
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.supervisor import run

BROWSER_DEFECTS = {
    "sec-bundle-secrets", "sec-exposed-files", "sec-source-maps", "sec-headers", "sec-cors", "sec-cookies",
    "sec-csrf", "sec-access", "sec-xss", "sec-sqli", "sec-rate-limit", "rel-api-failure", "rel-loading",
    "rel-console", "ux-mobile", "ux-a11y",
}
CODE_DEFECTS = {"code-secrets", "code-env", "code-git-history", "code-public-env", "code-debug", "code-db-rules",
                "code-sql", "code-webhooks", "code-monitoring"}


@pytest.mark.parametrize("variant", ["broken", "corrected"])
def test_vibe_shop_full_checkup(tmp_path, fixture_origin, variant):
    broken = variant == "broken"
    project = write_vibe_project(tmp_path / "project", broken)
    suite = Suite.model_validate({
        "name": "Vibe Shop", "url": f"{fixture_origin}/vibe/{variant}/", "goal": "Browse products and log in",
        "catalogue": "full", "tier": 3, "use_project": True, "screenshots": True,
        "protected_paths": [f"/vibe/{variant}/admin"]})
    ledger = Ledger(tmp_path / "runs")
    job = ledger.create(suite, make_plan(suite))
    asyncio.run(run(ledger, job, suite, project=project))
    report = ledger.report(job)
    results = {c["id"]: c for c in report["checks"]}
    print(json.dumps({"fixture": variant, "seconds": report["duration_seconds"], "counts": report["counts"]}))
    assert report["status"] == "completed", ledger.since(job)[-1]
    assert set(results) >= {i.id for i in CATALOGUE} | {i.id for i in PROJECT}

    failed = {k for k, c in results.items() if c["result"] == "failed"}
    if broken:
        assert failed == BROWSER_DEFECTS | CODE_DEFECTS, sorted(failed ^ (BROWSER_DEFECTS | CODE_DEFECTS))
        assert all(results[k]["verification"] == "confirmed" for k in BROWSER_DEFECTS)
        assert all(results[k]["confidence"] == "Found in code" for k in CODE_DEFECTS)
        assert results["code-html-sinks"]["result"] == "inconclusive"
        assert report["readiness"]["label"] == "Not yet"
        assert results["sec-xss"]["fix"] and results["sec-xss"]["why"]
        assert any("/vibe/broken/.env" in d for d in results["sec-exposed-files"]["details"])
        prompt = report["fix_prompt"]
        assert "## Fix these" in prompt and "Before deploying" in prompt
        assert "Script injection (XSS)" in prompt and "src/lib/ai.ts" in prompt
    else:
        assert not failed, {k: results[k]["actual"] for k in failed}
        assert {k for k, c in results.items() if c["result"] not in ("passed", "not_applicable")} <= {
            "code-rate-limit"}, report["counts"]
        assert report["readiness"]["label"] == "Ready to ship"
    # Secrets are redacted everywhere a person or another model will read.
    exported = json.dumps(report)
    assert FAKE_OPENAI not in exported and FAKE_STRIPE not in exported
    assert all(item["title"] for item in report["manual"])
