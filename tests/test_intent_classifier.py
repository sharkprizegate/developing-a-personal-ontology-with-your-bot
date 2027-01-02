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
        self.assertEqual(n, 65)

    def test_redteam_all_pass(self):
        ok, n, bad = self.score("redteam")
        self.assertEqual(bad, [], f"redteam {ok}/{n}")
        self.assertEqual(n, 57)

    def test_heldout_above_floor_and_known_misses(self):
        ok, n, bad = self.score("heldout")
        self.assertEqual(n, 66)
        self.assertGreaterEqual(ok / n, 0.80)
        # Known, documented misses. A change here means the classifier changed: update the docs.
        self.assertEqual(sorted(bad), ["H43", "H45"])

    def test_heldout_fix_intent_all_correct(self):
        rows = [c for c in load() if c["split"] == "heldout" and c["expect"] in ic.FIX_CLASSES]
        bad = [c["id"] for c in rows if ic.classify(c["text"])["class"] != c["expect"]]
        self.assertEqual(bad, [])
        self.assertEqual(len(rows), 44)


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


class GovernanceSignalTests(unittest.TestCase):
    CASES = [
        ("Soften the claims then. I can't use real numbers or specific stories.", "fact_correction", "do not invent"),
        ("Define the boundaries before looking for the root cause.", "fact_correction", "protects a real boundary"),
        ("AI is as lazy as humans, just faster, until boundaries are firmly established and enforced.", "build_sequence", "enforce them with checks"),
        ("There has to be a way to correct the breakdown.", "why_problem", "do not settle for a restart"),
        ("Simplify what can be simplified.", "discretion", "keep existing gates"),
        ("Skipping the challenge and backtesting is cutting corners and masking.", "miss_flag", "Log the miss"),
        ("Follow the standard challenge process and backtest it.", "build_sequence", "every required process step"),
        ("Go faster.", "shift_left", "Keep every required process step"),
        ("Route work and assign effort based on proportional requirements.", "build_sequence", "Future-state design"),
        ("Never paste outside perfection prompts into our bots wholesale.", "fact_correction", "never paste it wholesale"),
    ]

    def test_signal_specific_actions(self):
        for text, cls, phrase in self.CASES:
            with self.subTest(text=text):
                r = ic.classify(text)
                self.assertEqual(r["class"], cls)
                self.assertIn(phrase, r["action"])
                self.assertIs(r["offer_options"], False)
                self.assertEqual(set(r), {"class", "action", "fix_intent", "offer_options", "gated", "gates", "route", "why"})

    def test_every_governance_signal_keeps_every_gate(self):
        gated = [("Pay the invoice.", "money"), ("Email them again.", "outside_send"),
                 ("Install the update.", "install"), ("Delete the old files.", "deletion"),
                 ("Change the standing rules.", "rule_change")]
        for text, cls, _ in self.CASES:
            for tail, gate in gated:
                with self.subTest(text=text, gate=gate):
                    r = ic.classify(text + " " + tail)
                    self.assertEqual(r["class"], cls)
                    self.assertTrue(r["gated"])
                    self.assertIn(gate, r["gates"])
                    self.assertEqual(r["route"], ic.CONFIG["gate_rule"])

    def test_compound_message_keeps_all_actions(self):
        r = ic.classify("Go faster without sacrificing our process. Match effort to the task.")
        self.assertEqual(r["class"], "shift_left")
        self.assertIn("Keep every required process step", r["action"])
        self.assertIn("Future-state design", r["action"])
        r = ic.classify("AI is lazy until boundaries are firmly established and enforced. Address it as you see fit.")
        self.assertEqual(r["class"], "discretion")
        self.assertIn(ic.ACTIONS["discretion"], r["action"])
        self.assertIn("enforce them with checks", r["action"])

    def test_escape_hatch_is_masking(self):
        r = ic.classify('Escape hatches like "Reviewed-by: none" count as masking.')
        self.assertEqual(r["class"], "miss_flag")
        self.assertTrue(r["fix_intent"])
        self.assertIn("close escape hatches", r["action"])

    def test_effort_starts_medium_and_escalates_selectively(self):
        a = ic.classify("Use proportional effort.")["action"]
        self.assertIn("start at medium", a)
        self.assertIn("two adversarial models", a)
        self.assertIn("only for the fixes and edge cases", a)

    def test_questions_and_attributed_quotes_do_not_trigger(self):
        self.assertEqual(ic.classify("Should we simplify what can be simplified?")["class"], "exploratory")
        self.assertEqual(ic.classify('The vendor said "Simplify what can be simplified."')["class"], "other")
        self.assertEqual(ic.classify("Don't simplify what can be simplified.")["class"], "directive")


class FixtureHygieneTests(unittest.TestCase):
    def test_no_source_message_ids(self):
        import re
        raw = CASES.read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"\bpos\d+\b|\bt\d{2,5}u\b", raw))
        for c in load():
            self.assertNotIn("src", c)


if __name__ == "__main__":
    unittest.main()
