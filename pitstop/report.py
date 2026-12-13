"""Plain-language report additions and the repair prompt.

Everything here is computed from recorded checks and events. Model-written text
(the Crew Chief's summary) is kept separate and labelled, and never changes a
status, a count or the verdict.
"""
from __future__ import annotations

from .catalogue import MANUAL, guidance
from .secrets import redact

RANK = {"High": 0, "Medium": 1, "Low": 2, None: 3}


def confidence(check: dict) -> str:
    result, verification = check.get("result"), check.get("verification")
    attempts = check.get("attempts") or []
    if result == "failed":
        return {"confirmed": "Confirmed twice", "static": "Found in code"}.get(verification, "Observed")
    if result == "inconclusive" and attempts and attempts[0].get("status") == "failed":
        return "Seen once"
    if result == "inconclusive":
        return "Needs your review"
    if result in ("blocked", "untested"):
        return "Couldn't test"
    if result == "not_applicable":
        return "Not applicable"
    return "Passed"


def readiness(status: str, checks: list[dict]) -> dict:
    blockers = [c for c in checks if c["result"] == "failed" and c.get("severity") in ("High", "Medium")]
    if blockers:
        label = "Not yet"
        reason = f"{len(blockers)} problem(s) should be fixed before you deploy."
    elif status != "completed":
        label, reason = "Couldn't tell", "The inspection did not finish, so some checks never ran."
    else:
        label = "Ready to ship"
        minor = sum(c["result"] == "failed" for c in checks)
        review = sum(c["result"] in ("inconclusive", "blocked") for c in checks)
        reason = "No high or medium problems were found in the checks PitStop ran."
        if minor or review:
            reason += f" Still look at {minor} minor issue(s) and {review} item(s) PitStop couldn't settle."
    return {"label": label, "reason": reason, "blockers": [c["id"] for c in blockers]}


def enrich(report: dict, events: list[dict]) -> dict:
    for check in report["checks"]:
        check.setdefault("severity", "Medium")
        if advice := guidance(check["id"]):
            check.update(advice)
        elif check.get("proposed_by"):
            check.setdefault("why", f"Proposed by {check['proposed_by'].capitalize()} from your goal and the "
                             "pages it explored, then verified by the engine.")
            check.setdefault("fix", "Make the page behave as the expectation describes, then rerun the check.")
        check["confidence"] = confidence(check)
        if not check.get("details") and check.get("attempts"):
            check["details"] = check["attempts"][0].get("details", [])
    suite = report["suite"]
    full = suite.get("catalogue") == "full"
    report["readiness"] = readiness(report["status"], report["checks"])
    report["manual"] = [{"title": t, "detail": d} for t, d in MANUAL] if full else []
    report["notes"] = [e["note"] for e in events if e["type"] == "agent.note" and "note" in e]
    report["questions"] = [{"role": e.get("role", "foreman"), "question": e["question"]}
                           for e in events if e["type"] == "question.asked" and "question" in e]
    report["agent_views"] = [{"role": e.get("role", "foreman"), "screenshot": e["screenshot"], "message": e["message"]}
                             for e in events if e["type"] == "tool.called" and e.get("screenshot")]
    report["summary"] = next((e["summary"] for e in reversed(events) if e["type"] == "report.summary"), None)
    report["project"] = next((e["project"] for e in events if "project" in e), None)
    report["fix_prompt"] = fix_prompt(report)
    return report


def _issue(index: int, check: dict) -> list[str]:
    lines = [f"### {index}. {check['title']} ({check.get('severity', 'Medium')} · {check['confidence']})"]
    where = check.get("details") or []
    if where:
        lines.append("Where:")
        lines += [f"- {d}" for d in where[:8]]
    else:
        lines.append(f"Where: {check['path']}")
    lines.append(f"What PitStop observed: {check['actual']}")
    lines.append(f"Expected: {check['expected']}")
    if check.get("why"):
        lines.append(f"Why it matters: {check['why']}")
    if check.get("fix"):
        lines.append(f"How to fix: {check['fix']}")
    if check.get("steps") and check.get("proposed_by"):
        lines.append("Steps PitStop used: " + " ".join(check["steps"][1:]))
    lines.append("")
    return lines


def fix_prompt(report: dict) -> str:
    checks = report["checks"]
    failed = sorted((c for c in checks if c["result"] == "failed"), key=lambda c: RANK.get(c.get("severity"), 3))
    seen_once = [c for c in checks if c["confidence"] == "Seen once"]
    review = [c for c in checks if c["confidence"] == "Needs your review" and c.get("details")]
    stack = ", ".join((report.get("project") or {}).get("stack", [])) or "unknown stack"
    lines = [
        "You are helping me fix problems that PitStop QA found in my web app before I deploy it.",
        f"App: {report['suite']['name']} ({stack}), tested locally at {report['scope']}.",
        f"Goal I gave PitStop: {report['goal']}",
        "",
        "Rules:",
        "- Fix the issues in the order listed. Keep each change small and don't change unrelated behaviour.",
        "- Never paste secret values into code, logs or this chat. Use environment variables read on the server.",
        "- If a fix needs something only I can do (rotating a key, changing hosting settings), tell me the exact steps.",
        "- When you finish, list the files you changed so I can rerun PitStop QA to verify.",
        "",
    ]
    if not failed and not seen_once and not review:
        lines += ["PitStop found no problems to fix in the checks it ran. Review the manual checklist below.", ""]
    if failed:
        lines += ["## Fix these", ""]
        for index, check in enumerate(failed, 1):
            lines += _issue(index, check)
    if seen_once:
        lines += ["## Probably broken (seen once, couldn't be replayed safely)", ""]
        for index, check in enumerate(seen_once, len(failed) + 1):
            lines += _issue(index, check)
    if review:
        lines += ["## Please review (PitStop needs a human or code-level judgement)", ""]
        for check in review:
            lines.append(f"- {check['title']}: {check['actual']}")
            lines += [f"  - {d}" for d in check["details"][:5]]
        lines.append("")
    if report.get("manual"):
        lines += ["## Before deploying, also confirm (PitStop can't check these on localhost)", ""]
        lines += [f"- {m['title']}: {m['detail']}" for m in report["manual"]]
        lines.append("")
    # A backstop: the prompt is pasted into another AI tool, so no secret value may survive.
    return redact("\n".join(lines).strip()) + "\n"
