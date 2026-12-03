import asyncio
import json

import pytest

from pitstop.contracts import Observation, local_origin
from pitstop.foreman import order_checks
from pitstop.ledger import Ledger
from pitstop.plan import make_plan
from pitstop.supervisor import reconcile, run


@pytest.mark.parametrize("variant", ["broken", "corrected"])
def test_real_storefront(tmp_path, suite, fixture_origin, variant):
    suite = suite.model_copy(update={"url": f"{fixture_origin}/{variant}/"})
    ledger = Ledger(tmp_path)
    job_id = ledger.create(suite, make_plan(suite))
    asyncio.run(run(ledger, job_id, suite))
    report = ledger.report(job_id)
    found = {c["id"] for c in report["findings"]}
    expected = {"action", "layout-375", "image-alt"} if variant == "broken" else set()
    print(
        json.dumps(
            {
                "fixture": variant,
                "seconds": report["duration_seconds"],
                "counts": report["counts"],
                "confirmed": [
                    c["id"]
                    for c in report["findings"]
                    if c["verification"] == "confirmed"
                ],
            }
        )
    )
    assert report["status"] == "completed", ledger.since(job_id)[-1]
    assert found == expected, report
    graph = report["discovery"]["entry_graph"]
    assert graph["linked_paths"] == ["/orders", "/shipping"]
    assert graph["entry"] == f"/{variant}/"
    coverage = report["discovery"]["page_graph"]
    assert [page["entry"] for page in coverage["pages"]] == [graph["entry"], "/orders", "/shipping"]
    assert coverage["unreached"] == coverage["unavailable"] == []
    assert report["counts"]["passed"] == 7 - len(expected), report
    assert report["verdict"] == ("Needs repair" if expected else "Roadworthy")
    for check in report["findings"]:
        assert len(check["attempts"]) == 2
        assert check["verification"] == "confirmed"
        for attempt in check["attempts"]:
            assert (
                (tmp_path / job_id / attempt["screenshot"])
                .read_bytes()
                .startswith(b"\x89PNG")
            )
    stream = ledger.since(job_id)
    assert [e["seq"] for e in stream] == list(range(1, len(stream) + 1))
    assert Ledger(tmp_path).since(job_id, 3) == stream[3:]


def test_mixed_replay_is_inconclusive(suite):
    check = make_plan(suite)[1]
    failed = Observation(
        status="failed", actual="Expected heading absent.", signature="heading"
    )
    passed = Observation(status="passed", actual="Expected heading present.")
    result = reconcile(check, failed, passed)
    assert (result["result"], result["verification"]) == ("inconclusive", "unverified")
    with pytest.raises(ValueError):
        order_checks([check], ["unexpected"])


@pytest.mark.parametrize(
    "url",
    [
        "https://example.org/",
        "http://127.0.0.1.example.org",
        "http://user@localhost:5000",
        "file:///etc/test",
        "http://localhost:99999",
        "http://localhost:0",
    ],
)
def test_only_local_origins(url):
    with pytest.raises(ValueError):
        local_origin(url)


def test_restart_preserves_partial_results(tmp_path, suite):
    ledger = Ledger(tmp_path)
    plan = make_plan(suite)
    job_id = ledger.create(suite, plan)
    first = Observation(status="passed", actual="Successful HTML response.")
    ledger.record_check(job_id, reconcile(plan[0], first, None))
    ledger.recover()
    ledger.recover()
    report = ledger.report(job_id)
    assert report["status"] == "failed"
    assert report["verdict"] == "Incomplete"
    assert report["counts"]["passed"] == 1
    assert report["counts"]["untested"] == len(plan) - 1
    assert len([e for e in ledger.since(job_id) if e["type"] == "job.failed"]) == 1
