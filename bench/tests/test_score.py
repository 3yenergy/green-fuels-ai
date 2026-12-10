"""Tests for score.py. Run from the bench folder: python -m unittest discover -s tests"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BENCH = os.path.dirname(HERE)
sys.path.insert(0, BENCH)

import score  # noqa: E402


def num_item(value, abs_tol=None, rel_tol=None, iid="X1"):
    tol = {}
    if abs_tol is not None:
        tol["abs"] = abs_tol
    if rel_tol is not None:
        tol["rel"] = rel_tol
    return {"id": iid, "category": "c", "answer": {"type": "number", "value": value, "unit": "u", "tolerance": tol}}


class ParseNumber(unittest.TestCase):
    def test_plain_and_units(self):
        self.assertEqual(score.parse_number("845"), 845.0)
        self.assertEqual(score.parse_number("845.0 kg/m³"), 845.0)
        self.assertEqual(score.parse_number("about 7 % (V/V)"), 7.0)

    def test_minus_signs(self):
        self.assertEqual(score.parse_number("−47 °C"), -47.0)
        self.assertEqual(score.parse_number("–47"), -47.0)
        self.assertEqual(score.parse_number("-47"), -47.0)

    def test_separators(self):
        self.assertEqual(score.parse_number("1,557.0"), 1557.0)
        self.assertEqual(score.parse_number("1 557,0"), 1557.0)
        self.assertEqual(score.parse_number("1 557"), 1557.0)
        self.assertEqual(score.parse_number("91,16"), 91.16)
        self.assertEqual(score.parse_number("0,0186"), 0.0186)
        self.assertEqual(score.parse_number("1.234,5"), 1234.5)

    def test_scientific(self):
        self.assertAlmostEqual(score.parse_number("5e-05"), 5e-05)
        self.assertAlmostEqual(score.parse_number("1.8E-4 g/g"), 1.8e-4)

    def test_none(self):
        self.assertIsNone(score.parse_number("not stated"))


class Extract(unittest.TestCase):
    def test_last_answer_line_wins(self):
        text = "Answer: 1\nreconsidering\n**Answer:** 845.0"
        self.assertEqual(score.extract_answer(text), "845.0")

    def test_fullwidth_colon_and_case(self):
        self.assertEqual(score.extract_answer("answer：B"), "B")

    def test_fallback_last_line(self):
        self.assertEqual(score.extract_answer("The limit is\n845"), "845")

    def test_source_line(self):
        self.assertTrue(score.has_source("Source: EN 590:2025, Table 1\nAnswer: 845"))
        self.assertFalse(score.has_source("Source:\nAnswer: 845"))
        self.assertFalse(score.has_source("Answer: 845"))


class Grade(unittest.TestCase):
    def test_number_tolerance(self):
        it = num_item(85.6904, abs_tol=0.006)
        self.assertTrue(score.grade(it, "85.69")[0])
        self.assertFalse(score.grade(it, "85.7")[0])
        it = num_item(100.0, rel_tol=0.01)
        self.assertTrue(score.grade(it, "100.9")[0])
        self.assertFalse(score.grade(it, "101.5")[0])

    def test_exact_lookup(self):
        it = num_item(845.0, abs_tol=1e-9)
        self.assertTrue(score.grade(it, "845")[0])
        self.assertFalse(score.grade(it, "845.5")[0])

    def test_range(self):
        it = {"id": "R", "category": "c", "answer": {"type": "range", "min": 770, "max": 790, "unit": "u"}}
        self.assertTrue(score.grade(it, "780 kg/m³")[0])
        self.assertTrue(score.grade(it, "790")[0])
        self.assertFalse(score.grade(it, "800")[0])

    def test_choice(self):
        it = {"id": "C", "category": "c", "answer": {"type": "choice", "value": "B", "options": {}}}
        self.assertTrue(score.grade(it, "B")[0])
        self.assertTrue(score.grade(it, "(b) It does not meet the requirement.")[0])
        self.assertTrue(score.grade(it, "**B.**")[0])
        self.assertFalse(score.grade(it, "A")[0])
        self.assertEqual(score.grade(it, "Neither")[2], "unparsable")
        self.assertTrue(score.grade(it, "Option B")[0])
        self.assertTrue(score.grade(it, "choice (B): it does not meet the requirement")[0])
        self.assertFalse(score.grade(it, "Option A")[0])

    def test_choice_letter_must_stand_alone(self):
        # Cross-validation round 2: prose starting with the article "A" is not choice A.
        it = {"id": "C", "category": "c", "answer": {"type": "choice", "value": "A", "options": {}}}
        self.assertEqual(score.grade(it, "A blend of diesel and HVO fails density")[2], "unparsable")
        self.assertEqual(score.grade(it, "A or B")[2], "unparsable")
        self.assertTrue(score.grade(it, "A (EN 590)")[0])
        self.assertTrue(score.grade(it, "A: it meets the requirement")[0])

    def test_ambiguous_comma_tries_both_readings(self):
        # EU Official Journal tables print 1,375 for 1.375; 1,557 is a thousands separator.
        self.assertEqual(score.number_readings("1,375"), [1375.0, 1.375])
        self.assertEqual(score.number_readings("1,557.0"), [1557.0])
        ok, x, reason = score.grade(num_item(1.375, abs_tol=1e-9), "1,375")
        self.assertTrue(ok)
        self.assertEqual((x, reason), (1.375, "ok_decimal_comma"))
        self.assertTrue(score.grade(num_item(1557.0, abs_tol=0.05), "1,557")[0])
        self.assertFalse(score.grade(num_item(1.4, abs_tol=0.01), "1,375")[0])

    def test_comma_cases_that_are_not_ambiguous(self):
        # Cross-validation round 2. A leading zero makes the comma a decimal comma (OJ tables print 0,190).
        self.assertEqual(score.parse_number("0,190"), 0.19)
        self.assertFalse(score.grade(num_item(190.0, abs_tol=0.5), "0,190")[0])
        self.assertTrue(score.grade(num_item(0.19, abs_tol=1e-9), "0,190")[0])
        # Three zeros after the comma are read as a thousands separator only: no 1000x credit.
        self.assertEqual(score.number_readings("1,000"), [1000.0])
        self.assertFalse(score.grade(num_item(1.0, rel_tol=0.01), "1,000")[0])
        self.assertFalse(score.grade(num_item(100.0, rel_tol=0.01), "100,000")[0])
        # Scientific notation keeps both readings.
        self.assertEqual(score.number_readings("1,375e-2"), [13.75, 0.01375])
        self.assertTrue(score.grade(num_item(0.01375, rel_tol=0.001), "1,375e-2")[0])

    def test_abstain(self):
        it = {"id": "U", "category": "abstain", "answer": {"type": "abstain", "value": "UNKNOWN"}}
        self.assertTrue(score.grade(it, "UNKNOWN")[0])
        self.assertTrue(score.grade(it, "Unknown.")[0])
        self.assertFalse(score.grade(it, "845")[0])

    def test_abstaining_on_answerable_item_is_wrong(self):
        ok, _, reason = score.grade(num_item(845.0), "UNKNOWN")
        self.assertFalse(ok)
        self.assertEqual(reason, "abstained")


class EndToEnd(unittest.TestCase):
    def test_dev_gold_is_perfect(self):
        items = score.load_jsonl(os.path.join(BENCH, "data", "dev.jsonl"))
        self.assertEqual(len(items), 47)
        preds = [{"id": i["id"], "response": score.gold_answer(i)} for i in items]
        reports, unknown = score.score(items, preds)
        self.assertEqual(reports[0]["accuracy"], 1.0)
        self.assertEqual(unknown, [])

    def test_runs_conditions_and_missing(self):
        items = [num_item(1.0, abs_tol=0.01, iid="A"), num_item(2.0, abs_tol=0.01, iid="B")]
        preds = [
            {"id": "A", "answer": "1.0", "condition": "no_tools", "run": 0},
            {"id": "A", "answer": "9.0", "condition": "no_tools", "run": 1},
            {"id": "A", "answer": "1.0", "condition": "with_tools", "run": 0},
            {"id": "B", "answer": "2.0", "condition": "with_tools", "run": 0},
            {"id": "Z", "answer": "0"},
        ]
        reports, unknown = score.score(items, preds)
        by_cond = {r["condition"]: r for r in reports}
        self.assertAlmostEqual(by_cond["no_tools"]["accuracy"], 0.25)
        self.assertEqual(by_cond["no_tools"]["missing"], ["B"])
        self.assertEqual(by_cond["no_tools"]["runs"], 2)
        self.assertAlmostEqual(by_cond["with_tools"]["accuracy"], 1.0)
        self.assertEqual(unknown, ["Z"])

    def test_cli_writes_json(self):
        items_path = os.path.join(BENCH, "data", "dev.jsonl")
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "r.json")
            rc = score.main(["--items", items_path, "--self-check", "--json", out])
            self.assertEqual(rc, 0)
            with open(out, encoding="utf-8") as f:
                self.assertEqual(json.load(f)["reports"][0]["accuracy"], 1.0)


class DataFile(unittest.TestCase):
    def test_schema(self):
        items = score.load_jsonl(os.path.join(BENCH, "data", "dev.jsonl"))
        ids = set()
        for it in items:
            for key in ("id", "version", "split", "category", "question", "answer", "sources", "as_of",
                        "requires", "difficulty", "canary"):
                self.assertIn(key, it, it.get("id"))
            self.assertNotIn(it["id"], ids)
            ids.add(it["id"])
            self.assertEqual(it["split"], "dev")
            self.assertIn("canary GUID", it["canary"])
            self.assertIn(it["answer"]["type"], {"number", "range", "choice", "abstain"})
            self.assertTrue(it["sources"])


if __name__ == "__main__":
    unittest.main()
