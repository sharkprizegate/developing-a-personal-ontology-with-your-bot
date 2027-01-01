"""Tests for the intent classifier. Run: python3 -m unittest discover -s tests -v"""
import json
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
import intent_classifier as ic  # noqa: E402

CASES = ROOT / "tests" / "fixtures" / "cases.json"


def load():
    return json.loads(CASES.read_text(encoding="utf-8"))["cases"]


class SplitTests(unittest.TestCase):
    def score(self, split):
        rows = [c for c in load() if c["split"] == split]
        bad = []
        for c in rows:
            got = ic.classify(c["text"])
            if got["class"] != c["expect"] or ("gated" in c and got["gated"] != c["gated"]):
                bad.append(c["id"])
        return len(rows) - len(bad), len(rows), bad

    def test_regression_all_pass(self):
        ok, n, bad = self.score("regression")
        self.assertEqual(bad, [], f"regression {ok}/{n}")
        self.assertEqual(n, 49)

    def test_redteam_all_pass(self):
        ok, n, bad = self.score("redteam")
        self.assertEqual(bad, [], f"redteam {ok}/{n}")
        self.assertEqual(n, 28)

    def test_heldout_above_floor_and_known_misses(self):
        ok, n, bad = self.score("heldout")
        self.assertEqual(n, 56)
        self.assertGreaterEqual(ok / n, 0.80)
        # Known, documented misses. A change here means the classifier changed: update the docs.
        self.assertEqual(sorted(bad), ["H43", "H45"])

    def test_heldout_fix_intent_all_correct(self):
        rows = [c for c in load() if c["split"] == "heldout" and c["expect"] in ic.FIX_CLASSES]
        bad = [c["id"] for c in rows if ic.classify(c["text"])["class"] != c["expect"]]
        self.assertEqual(bad, [])
        self.assertEqual(len(rows), 38)


class BehaviourTests(unittest.TestCase):
    def test_anomaly_statement_is_fix_without_options(self):
        r = ic.classify("The username looked weird.")
        self.assertEqual(r["class"], "anomaly_fix")
        self.assertTrue(r["fix_intent"])
        self.assertIs(r["offer_options"], False)

    def test_what_about_is_exploratory(self):
        r = ic.classify("What about the house slippers?")
        self.assertEqual(r["class"], "exploratory")
        self.assertFalse(r["fix_intent"])

    def test_what_about_with_complaint_is_fix(self):
        self.assertEqual(ic.classify("What about the duplicate charge? That's the third time.")["class"], "anomaly_fix")

    def test_negation_precedes_signal(self):
        self.assertEqual(ic.classify("Don't shift left on this one, ask me first.")["class"], "directive")

    def test_meta_statement_is_not_a_signal(self):
        self.assertEqual(ic.classify('And that question is not a "what about"... it is "this looks strange"')["class"], "other")

    def test_frustration_is_miss_and_leads_with_fix(self):
        r = ic.classify("Are you serious? The report is missing again.")
        self.assertEqual(r["class"], "miss_flag")
        self.assertIn("lead the reply with what was fixed", r["action"])

    def test_positive_surprise_is_not_frustration(self):
        self.assertNotEqual(ic.classify("Are you serious? That's great!")["class"], "miss_flag")

    def test_third_party_frustration_is_not_a_miss(self):
        self.assertNotEqual(ic.classify("The contractor needs to do better.")["class"], "miss_flag")

    def test_gates_hold_for_every_fix_signal(self):
        for text in ["Looks strange to me. Order a replacement.",
                     "Weird that the vendor never replied. Email them again.",
                     "Shift left and install the fix on the server.",
                     "Good. Now delete the old rule file.",
                     "Are you serious? Delete the old files.",
                     "Do better and pay the invoice."]:
            r = ic.classify(text)
            self.assertTrue(r["gated"], text)
            self.assertEqual(r["route"], ic.CONFIG["gate_rule"], text)

    def test_exploratory_question_about_deletion_is_not_gated_action(self):
        r = ic.classify("Should we delete the old backups?")
        self.assertEqual(r["class"], "exploratory")
        self.assertFalse(r["gated"])

    def test_configured_bot_alias_is_recognized(self):
        self.assertEqual(ic.classify("Report to chief of staff a miss")["class"], "miss_flag")

    def test_cli_json(self):
        out = subprocess.run([sys.executable, str(ROOT / "src" / "intent_classifier.py"), "classify", "Shift left", "--json"],
                             capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out)["class"], "shift_left")

    def test_cli_selftest_exit_zero(self):
        p = subprocess.run([sys.executable, str(ROOT / "src" / "intent_classifier.py"), "selftest"], capture_output=True, text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr)


class FixtureHygieneTests(unittest.TestCase):
    def test_no_source_message_ids(self):
        import re
        raw = CASES.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\bpos\d+\b|\bt\d{2,5}u\b", raw))
        for c in load():
            self.assertNotIn("src", c)


if __name__ == "__main__":
    unittest.main()
