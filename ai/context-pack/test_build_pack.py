"""Run with:  python -m unittest discover ai/context-pack"""

import copy
import sys
import unittest
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_pack as bp  # noqa: E402

NO_CONTEXT = Path("/no/such/context.yaml")


class PackTests(unittest.TestCase):
    def setUp(self):
        self.pack = bp.load_yaml(bp.EXAMPLE)

    def test_example_builds(self):
        files, notes, _ = bp.build(bp.EXAMPLE, NO_CONTEXT, today=date(2027, 1, 5))
        self.assertEqual(len(files), 6)
        self.assertIn("| Clearwater Fund 2026 | $42,000 | $27,500 | $14,500 |", files["03-where-things-stand.md"])
        self.assertEqual(len(notes), 1)  # only the missing context.yaml

    def test_expected_money_is_never_free(self):
        self.assertNotIn("lakeside", [r["fund"] for r in bp.balances(self.pack)])

    def test_example_answer_matches_the_arithmetic(self):
        free = {r["fund"]: r["free"] for r in bp.balances(self.pack)}
        self.assertIn(bp.money(free["clearwater"]), self.pack["questions"][0]["answer"])

    def test_test_mode_hides_every_answer(self):
        files, _, pack = bp.build(bp.EXAMPLE, NO_CONTEXT, today=date(2027, 1, 5))
        text = "\n".join(bp.without_answers(files).values())
        self.assertNotIn(bp.ANSWERS, text)
        for q in pack["questions"]:
            self.assertNotIn(q["answer"], text)

    def test_old_numbers_are_flagged(self):
        files, _, _ = bp.build(bp.EXAMPLE, NO_CONTEXT, today=date(2027, 3, 1))
        self.assertIn("days old", files["00-start-here.md"])

    def test_overspent_fund_is_flagged(self):
        self.pack["position"]["commitments"][0]["amount"] = 50000
        notes = bp.warnings(self.pack, date(2027, 1, 5), False)
        self.assertTrue(any("$11,500 more than it has" in n for n in notes))

    def test_missing_source_stops_the_build(self):
        del self.pack["position"]["cash"][0]["source"]
        self.assertIn("position.cash[0]: missing source", bp.check(self.pack))

    def test_amount_as_text_stops_the_build(self):
        self.pack["position"]["cash"][0]["amount"] = "$42,000"
        self.assertTrue(any("plain number" in e for e in bp.check(self.pack)))

    def test_unknown_fund_stops_the_build(self):
        self.pack["position"]["cash"][0]["fund"] = "typo"
        self.assertTrue(any("does not match" in e for e in bp.check(self.pack)))

    def test_private_data_stops_the_build_without_being_printed(self):
        for text in ("123-45-6789", "4111 1111 1111 1111", "account 000123456789"):
            pack = copy.deepcopy(self.pack)
            pack["project"]["goals"].append(text)
            errors = bp.check(pack)
            self.assertTrue(any("looks like" in e for e in errors), text)
            self.assertFalse(any(text in e for e in errors), text)
        self.pack["project"]["payroll"] = "x"
        self.assertTrue(any("should not be in the pack" in e for e in bp.check(self.pack)))

    def test_clean_example_has_no_private_data(self):
        self.assertEqual(bp.find_private(self.pack), [])

    def test_approval_limits_come_from_context(self):
        files, _, _ = bp.build(bp.EXAMPLE, bp.REPO_ROOT / "ai" / "context.example.yaml", today=date(2027, 1, 5))
        self.assertIn("Three bids needed above: $30,000", files["02-money-rules.md"])


if __name__ == "__main__":
    unittest.main()
