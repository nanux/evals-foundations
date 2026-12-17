import unittest

from evals.dataset import load_cases
from evals.reviewer import Finding, Review
from evals.scorers import catch_check


class CatchCheckTest(unittest.TestCase):
    def setUp(self):
        self.cases = {c.id: c for c in load_cases("data/cases.jsonl")}

    def test_finding_near_the_known_line_counts(self):
        case = self.cases["syn-001-off-by-one"]
        review = Review(findings=[Finding(file="pager.py", line=4, severity="bug", description="wrong start")])
        result = catch_check(case, review)
        self.assertTrue(result.caught)
        self.assertEqual(result.false_alarms, 0)

    def test_keyword_match_counts_even_on_a_far_line(self):
        case = self.cases["syn-002-sql-injection"]
        review = Review(findings=[Finding(file="./users.py", line=40, severity="bug", description="SQL injection risk")])
        self.assertTrue(catch_check(case, review).caught)

    def test_wrong_file_is_a_miss_and_a_false_alarm(self):
        case = self.cases["syn-003-missing-await"]
        review = Review(findings=[Finding(file="src/other.ts", line=3, severity="risk", description="await")])
        result = catch_check(case, review)
        self.assertFalse(result.caught)
        self.assertEqual(result.false_alarms, 1)

    def test_clean_case_counts_serious_findings_as_false_alarms(self):
        case = self.cases["syn-004-clean-rename"]
        review = Review(findings=[
            Finding(file="retry.go", line=3, severity="bug", description="loop"),
            Finding(file="retry.go", line=1, severity="nit", description="naming"),
        ])
        result = catch_check(case, review)
        self.assertIsNone(result.caught)
        self.assertEqual(result.false_alarms, 1)


if __name__ == "__main__":
    unittest.main()
