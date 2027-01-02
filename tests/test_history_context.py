import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import history_context as hc
import intent_classifier as ic


def event(i, result="failure", problem="p", kind="attempt", **kw):
    return dict(id=f"E{i}", problem_id=problem, at=f"2027-01-01T{i:02d}:00:00+00:00",
                kind=kind, result=result, **kw)


class HistoryContextTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(hc.FIXTURES.read_text(encoding="utf-8"))

    def test_reassessment_fixtures(self):
        ok, n, fails = hc.selftest(verbose=False)
        self.assertEqual(n, 23)
        self.assertEqual(fails, [])

    def test_rescope_is_system_flag_without_penalty(self):
        r = ic.classify("Restate the problem in your own words and name what the failures ruled out.")
        self.assertEqual(r["class"], "failure_rescope")
        self.assertIn("System-level flag, not a bot miss", r["action"])
        self.assertIn("do not log a miss or apply a penalty", r["action"])
        self.assertIs(r["offer_options"], False)
        q = hc.query_history([event(1), event(2), event(3)], "p")
        self.assertEqual((q["classification"], q["level"], q["penalty"]), ("failure_rescope", "system", 0))
        self.assertTrue(q["rescope_due"])

    def test_separate_problems_and_unrelated_context_do_not_combine(self):
        rows = [event(1), event(2), event(3, problem="other", topic=["shared"])]
        q = hc.query_history(rows, "p", related_topics=["shared"])
        self.assertEqual(q["failures"], 2)
        self.assertFalse(q["rescope_due"])
        self.assertEqual([r["id"] for r in q["related"]], ["E3"])

    def test_only_valid_rescope_or_verified_success_resets_count(self):
        rows = [event(1), event(2), event(3)]
        invalid = rows + [event(4, kind="rescope", validated=False)]
        self.assertTrue(hc.query_history(invalid, "p")["rescope_due"])
        valid = rows + [event(4, kind="rescope", validated=True), event(5)]
        self.assertEqual(hc.query_history(valid, "p")["failures"], 1)
        unverified = rows + [event(4, result="success", outcome_verified=False)]
        self.assertEqual(hc.query_history(unverified, "p")["failures"], 4)
        verified = rows + [event(4, result="success", outcome_verified=True)]
        self.assertEqual(hc.query_history(verified, "p")["failures"], 0)

    def test_duplicate_records_are_counted_once(self):
        one = event(1)
        q = hc.query_history([one, copy.deepcopy(one), event(2)], "p")
        self.assertEqual(q["failures"], 2)

    def test_new_classes_preserve_gates_and_output_fields(self):
        for text, cls in [
            ("Restate the problem in your own words. Delete the old files.", "failure_rescope"),
            ("You declared it done without verifying the outcome. Pay the invoice.", "outcome_unverified"),
        ]:
            r = ic.classify(text)
            self.assertEqual(r["class"], cls)
            self.assertTrue(r["gated"])
            self.assertEqual(r["route"], ic.CONFIG["gate_rule"])
            self.assertEqual(set(r), {"class", "action", "fix_intent", "offer_options", "gated", "gates", "route", "why"})

    def test_query_does_not_modify_history(self):
        rows = self.data["history"]["records"]
        before = copy.deepcopy(rows)
        hc.query_history(rows, "signal-delivery")
        self.assertEqual(rows, before)


    def test_combined_messages_preserve_signals_regardless_of_order(self):
        cases = [
            ("Restating the problem is not a bot miss. This is a miss. You declared it done without verifying the outcome.",
             "miss_flag", [ic.ACTIONS["miss_flag"], ic.RESCOPE_ACTION, ic.OUTCOME_ACTION]),
            ("You declared it done without verifying the outcome. Restating the problem is not a bot miss. This is a miss.",
             "miss_flag", [ic.ACTIONS["miss_flag"], ic.OUTCOME_ACTION, ic.RESCOPE_ACTION]),
            ("Don't log this as a miss. You declared it done without verifying the outcome.",
             "outcome_unverified", [ic.OUTCOME_ACTION]),
            ("You declared it done without verifying the outcome. Restating the problem is not a bot miss.",
             "outcome_unverified", [ic.OUTCOME_ACTION, ic.RESCOPE_ACTION]),
            ("You skipped the reassessment. A reassessment is not a bot miss.",
             "miss_flag", [ic.SKIPPED_RESCOPE_ACTION]),
        ]
        for text, cls, actions in cases:
            with self.subTest(text=text):
                r = ic.classify(text)
                self.assertEqual(r["class"], cls)
                self.assertEqual(r["action"], " ".join(actions))

if __name__ == "__main__":
    unittest.main()
