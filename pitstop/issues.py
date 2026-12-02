"""Project issue history from immutable observations up to a selected run."""
import hashlib
import json


def issue_history(runs):
    issues = {}
    for job, results in runs:
        suite = job["suite"]
        for check in results:
            contract = [suite["url"], check["id"], check["owner"], check["path"],
                        check["expected"], check["steps"]]
            fingerprint = hashlib.sha256(json.dumps(contract, ensure_ascii=True).encode()).hexdigest()
            issue = issues.get(fingerprint)
            if check["result"] == "failed" and check["verification"] == "confirmed":
                if issue is None:
                    issue = issues[fingerprint] = {"fingerprint": fingerprint, "check_id": check["id"],
                                                   "first_seen":job["id"]}
                issue.update(status="open", last_verified=job["id"], revision=suite.get("revision"))
            elif issue and check["result"] == "passed":
                issue.update(status="resolved", last_verified=job["id"], revision=suite.get("revision"))
    return list(issues.values())
