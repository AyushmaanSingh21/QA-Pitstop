"""Project issue history from immutable observations up to a selected run.

An issue's fingerprint covers the complete oracle contract (target, check,
owner, path, expectation and steps), so only an equivalent retest can resolve
or reopen it. A retest under a changed contract for the same check flags
oracle drift instead: the historical issue is neither resolved nor reconfirmed.
"""
import hashlib
import json


def issue_history(runs):
    runs = list(runs)
    issues = {}
    latest = runs[-1][0]["id"] if runs else None
    for job, results in runs:
        suite = job["suite"]
        for check in results:
            identity = [suite["url"], check["id"], check["owner"]]
            contract = [*identity, check["path"], check["expected"], check["steps"]]
            fingerprint = hashlib.sha256(json.dumps(contract, ensure_ascii=True).encode()).hexdigest()
            for other in issues.values():
                if other["identity"] == identity and other["fingerprint"] != fingerprint and other["status"] == "open":
                    other["oracle_drift"] = job["id"]
            issue = issues.get(fingerprint)
            if check["result"] == "failed" and check["verification"] == "confirmed":
                if issue is None:
                    issue = issues[fingerprint] = {"fingerprint": fingerprint, "identity": identity,
                                                   "check_id": check["id"], "first_seen": job["id"]}
                issue.update(status="open", last_verified=job["id"], revision=suite.get("revision"))
            elif issue and check["result"] == "passed":
                issue.update(status="resolved", last_verified=job["id"], revision=suite.get("revision"))
            if issue:
                issue["oracle_drift"] = None
                issue.update(last_attempt=job["id"], last_attempt_result=check["result"])
    for issue in issues.values():
        issue["verified_in_latest_run"] = issue["last_verified"] == latest
        issue.pop("identity")
    return list(issues.values())
