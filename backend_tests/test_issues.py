from pitstop.issues import issue_history


def test_only_equivalent_pass_resolves_and_later_failure_reopens():
    def run(i, status, expected="Subtotal equals price times quantity"):
        job = {"id":str(i),"suite":{"url":"http://localhost:8000/cart","revision":str(i)}}
        check = {"id":"subtotal-v1","owner":"wrench","path":"/cart","expected":expected,
                 "steps":["read price, quantity, total"],"verification":"confirmed" if status=="failed" else "observed","result":status}
        return job,[check]
    history = [run(1,"failed"),run(2,"blocked"),run(3,"passed","Total includes shipping")]
    issue, = issue_history(history)
    assert (issue["status"],issue["last_verified"]) == ("open","1")
    history.append(run(4,"passed"))
    assert issue_history(history)[0]["status"] == "resolved"
    history.append(run(5,"failed"))
    issue, = issue_history(history)
    assert (issue["status"],issue["first_seen"],issue["last_verified"]) == ("open","1","5")


def test_changed_oracle_flags_drift_and_blocked_retests_are_not_verification():
    def run(i, status, expected="Subtotal equals price times quantity"):
        job = {"id": str(i), "suite": {"url": "http://localhost:8000/cart", "revision": str(i)}}
        check = {"id": "oracle-cart", "owner": "wrench", "path": "/", "expected": expected, "steps": ["s"],
                 "verification": "confirmed" if status == "failed" else "observed", "result": status}
        return job, [check]
    history = [run(1, "failed"), run(2, "blocked")]
    issue, = issue_history(history)
    assert issue["status"] == "open" and issue["last_attempt_result"] == "blocked"
    assert not issue["verified_in_latest_run"] and issue["oracle_drift"] is None
    history.append(run(3, "passed", "Subtotal includes shipping"))
    issue, = issue_history(history)
    assert (issue["status"], issue["oracle_drift"], issue["last_verified"]) == ("open", "3", "1")
    history.append(run(4, "failed"))
    issue, = issue_history(history)
    assert issue["oracle_drift"] is None and issue["verified_in_latest_run"]
