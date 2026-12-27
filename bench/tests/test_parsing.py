"""Edge cases of answer parsing. Run from the bench folder: python -m unittest discover -s tests"""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import score  # noqa: E402


class Choice(unittest.TestCase):
    def test_read_as_a_choice(self):
        for text, want in [("B", "B"), ("e", "E"), ("B.", "B"), ("(B)", "B"), ("(B) It does not meet", "B"), ("Option B", "B"),
                           ("Option B is correct", "B"), ("choice E, because line 4 repeats line 3", "E"), ("B (EN 590)", "B"),
                           ("B: it fails", "B"), ("B, because the density is too low", "B"), ("**C**", "C"),
                           ("D - line 4", "D"), ("A) It meets the requirement", "A"), ("A, a blend of this kind passes", "A")]:
            self.assertEqual(score.parse_choice(text), want, text)

    def test_not_read_as_a_choice(self):
        for text in ["A-grade winter diesel", "A/B test", "A, B, and C all fail", "A or B", "A and B", "Option A or B", "(A) or (B)",
                     "A blend of both", "A calculation shows it fails", "Both", "F", "UNKNOWN", ""]:
            self.assertIsNone(score.parse_choice(text), text)


class Number(unittest.TestCase):
    def test_groups_and_lists(self):
        for text, want in [("10 20", 10.0), ("10, 20", 10.0), ("2 730", 2730.0), ("2,730", 2730.0), ("2'730", 2730.0),
                           ("165 465 EUR", 165465.0), ("1 234 567.8", 1234567.8), ("91,16", 91.16), ("0,5777", 0.5777),
                           ("2040", 2040.0), ("2030 100", 2030.0), ("-47", -47.0), ("\u2212 47", -47.0), ("1.2e3", 1200.0),
                           ("8.05 GJ/t", 8.05), ("4,500 t", 4500.0), ("1.234,5", 1234.5), ("312.5 m\u00b3", 312.5)]:
            self.assertEqual(score.parse_number(text), want, text)


if __name__ == "__main__":
    unittest.main()
