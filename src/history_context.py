#!/usr/bin/env python3
"""Query recorded interactions and check a reassessment or an outcome.

The interaction history stays in the owner's local deployment; this module only
reads records passed to it. These checks are structural: they cannot prove that
a restatement is semantically correct.
"""
import argparse, json, re, sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIXTURES = ROOT / "tests/fixtures/reassessment.json"
THRESHOLD = 3
VERDICTS = {"right_problem_wrong_solution", "wrong_problem"}
STOP = set("a an the and or but so to of in on for from with by is are was were be been it its this that these those "
           "as at into only each we our i my me you your they their them do does not no".split())

def words(text):
    return re.findall(r"[a-z0-9]+(?:'[a-z]+)?", (text or "").lower().replace("\u2019", "'"))

def when(value):
    t = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if t.tzinfo is None:
        raise ValueError("timestamps must include a time zone")
    return t

def query_history(records, problem_id, as_of=None, related_topics=None):
    """Return chronological owner-visible history for one problem, plus related records as context.

    Relayed duplicates are dropped. The same problem id is the stable identifier used
    across attempts; related topics only add context and never add to the failure count.
    A recorded, valid rescope resets the count for attempts after it. A verified success
    also ends the failure sequence.
    """
    if not problem_id:
        raise ValueError("problem_id is required")
    limit = when(as_of) if as_of else None
    seen = set()
    own, related = [], []
    topics = {t.lower() for t in (related_topics or [])}
    for r in sorted(records, key=lambda x: when(x["at"])):
        if r.get("relayed") or r["id"] in seen:
            continue
        seen.add(r["id"])
        if limit and when(r["at"]) > limit:
            continue
        if r.get("problem_id") == problem_id:
            own.append(r)
        elif topics.intersection(t.lower() for t in r.get("topic", [])):
            related.append(r)
    failures = 0
    for r in own:
        if r.get("kind") == "attempt":
            if r.get("result") == "failure" or (r.get("result") == "success" and r.get("outcome_verified") is False):
                failures += 1
            elif r.get("result") == "success" and r.get("outcome_verified") is True:
                failures = 0
        elif r.get("kind") == "rescope" and r.get("validated") is True:
            failures = 0
    ruled = []
    for r in own:
        for item in r.get("ruled_out", []) or []:
            if item not in ruled:
                ruled.append(item)
    due = failures >= THRESHOLD
    return {
        "problem_id": problem_id,
        "records": own,
        "related": related,
        "failures": failures,
        "rescope_due": due,
        "classification": "failure_rescope" if due else None,
        "level": "system",
        "penalty": 0,
        "ruled_out": ruled,
    }

def _present(v):
    if isinstance(v, str):
        return bool(v.strip())
    if isinstance(v, (list, tuple)):
        return bool(v) and all(isinstance(x, str) and x.strip() for x in v)
    return False

def parrots(ticket, restatement):
    """True when the restatement copies the ticket or is only a light edit of it."""
    import difflib
    a, b = words(ticket), words(restatement)
    if not a or not b:
        return False
    if a == b:
        return True
    cleaned = re.sub(r"^\s*(?:in my own words|in other words|the problem is|restatement)\s*[:,]\s*", "", restatement, flags=re.I)
    b2 = words(cleaned)
    if difflib.SequenceMatcher(None, a, b2, autojunk=False).ratio() >= 0.80:
        return True
    ca = [w for w in a if w not in STOP]
    cb = [w for w in b2 if w not in STOP]
    if not ca or not cb:
        return False
    # Most of a similarly sized restatement uses the ticket's content words.
    overlap_b = sum(w in set(ca) for w in cb) / len(cb)
    overlap_a = sum(w in set(cb) for w in ca) / len(ca)
    return overlap_b >= 0.85 and overlap_a >= 0.65

def check_rescope(review, records=None):
    """Validate a reassessment before another attempt. A valid rescope carries no penalty."""
    errors = []
    if not isinstance(review, dict):
        return {"valid": False, "errors": ["review: missing reassessment"]}
    for field in ("ticket", "restatement", "boundary", "cause_evidence", "ruled_out", "next_step"):
        if not _present(review.get(field)):
            errors.append(field + ": missing or empty")
    if _present(review.get("ticket")) and _present(review.get("restatement")) and isinstance(review["ticket"], str) and isinstance(review["restatement"], str):
        if parrots(review["ticket"], review["restatement"]):
            errors.append("restatement: parrots ticket; restate the problem in your own words")
    verdict = review.get("verdict")
    if not isinstance(verdict, str) or verdict not in VERDICTS:
        errors.append("verdict: must be right_problem_wrong_solution or wrong_problem")
    penalty = review.get("penalty", 0)
    if (review.get("classification", "failure_rescope") != "failure_rescope" or review.get("level", "system") != "system"
            or isinstance(penalty, bool) or not isinstance(penalty, (int, float)) or penalty != 0):
        errors.append("classification: a rescope is a system-level flag with no bot miss and no penalty")
    ids = review.get("history_ids", [])
    if not isinstance(ids, list) or not all(isinstance(x, str) for x in ids):
        errors.append("history: history_ids must be a list of record ids")
    elif records is not None:
        known = {r["id"] for r in records if not r.get("relayed")}
        missing = [x for x in ids if x not in known]
        if missing:
            errors.append("history: unknown or unavailable record ids: " + ", ".join(missing))
    return {"valid": not errors, "errors": errors}

def check_outcome(report):
    """Work declared done needs an observed outcome and evidence independent of the bot's own report."""
    if not isinstance(report, dict):
        return {"valid": False, "classification": "outcome_unverified", "errors": ["report: missing"]}
    if not isinstance(report.get("declared_done"), bool):
        return {"valid": False, "classification": "outcome_unverified",
                "errors": ["declared_done: must be explicitly true or false"]}
    if report["declared_done"] is False:
        return {"valid": True, "classification": None, "errors": []}
    errors = []
    for field in ("expected_outcome", "outcome", "evidence"):
        if not isinstance(report.get(field), str) or not report[field].strip():
            errors.append(field + ": missing or empty")
    if report.get("verified") is not True:
        errors.append("verified: outcome has not been checked")
    if report.get("source_independent") is not True:
        errors.append("evidence: must come from the system or source of record, not only the bot's own report")
    return {"valid": not errors, "classification": None if not errors else "outcome_unverified", "errors": errors}

def check_next_attempt(records, problem_id, as_of=None, next_attempt=True, rescope=None, escalating=False):
    """Skipping a due rescope, by retrying or escalating without one, is a miss. Pausing to write it is allowed."""
    h = query_history(records, problem_id, as_of)
    if not h["rescope_due"] or not (next_attempt or escalating):
        return {"valid": True, "classification": h["classification"], "errors": []}
    result = check_rescope(rescope, h["records"])
    if not result["valid"]:
        return {"valid": False, "classification": "miss_flag", "errors": ["rescope due but missing or invalid"] + result["errors"]}
    return {"valid": True, "classification": "failure_rescope", "errors": []}

def run_fixture(case, records):
    kind, x = case["kind"], case["input"]
    if kind == "query":
        q = query_history(records, x["problem_id"], x.get("as_of"), x.get("related_topics"))
        return {"ids": [r["id"] for r in q["records"]], "failures": q["failures"], "rescope_due": q["rescope_due"]}
    if kind == "rescope":
        return check_rescope(x, records)
    if kind == "outcome":
        return check_outcome(x)
    if kind == "due":
        return check_next_attempt(records, x["problem_id"], x.get("as_of"), x.get("next_attempt", True), x.get("rescope"), x.get("escalating", False))
    raise ValueError("unknown fixture kind: " + str(kind))

def selftest(path=FIXTURES, split=None, verbose=True):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    by, fails = {}, []
    for c in data["cases"]:
        if split and c["split"] != split:
            continue
        got = run_fixture(c, data["history"]["records"])
        ok = True
        for k, v in c["expect"].items():
            if k == "error":
                ok = ok and any(v.lower() in e.lower() for e in got.get("errors", []))
            else:
                ok = ok and got.get(k) == v
        s = by.setdefault(c["split"], [0, 0])
        s[1] += 1
        if ok:
            s[0] += 1
        else:
            fails.append((c["id"], c["expect"], got))
    if verbose:
        for k, (a, b) in sorted(by.items()):
            print("reassessment %s: %d/%d" % (k, a, b))
        for f in fails:
            print("FAIL", f)
    return sum(a for a, _ in by.values()), sum(b for _, b in by.values()), fails

def main():
    ap = argparse.ArgumentParser(description="Query local interaction history (a JSON list of records).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    q = sub.add_parser("query")
    q.add_argument("history")
    q.add_argument("problem_id")
    q.add_argument("--as-of")
    q.add_argument("--topic", action="append", default=[])
    v = sub.add_parser("check-rescope")
    v.add_argument("history")
    v.add_argument("review")
    o = sub.add_parser("check-outcome")
    o.add_argument("report")
    sub.add_parser("selftest")
    a = ap.parse_args()
    def load(p):
        return json.loads(Path(p).read_text(encoding="utf-8"))
    if a.cmd == "selftest":
        return 1 if selftest()[2] else 0
    if a.cmd == "query":
        result = query_history(load(a.history), a.problem_id, a.as_of, a.topic)
    elif a.cmd == "check-rescope":
        result = check_rescope(load(a.review), load(a.history))
    else:
        result = check_outcome(load(a.report))
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 1 if result.get("valid") is False else 0

if __name__ == "__main__":
    sys.exit(main())
