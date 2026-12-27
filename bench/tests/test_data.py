"""Checks of the published data files. Run from the bench folder: python -m unittest discover -s tests"""
import json
import os
import unittest
from collections import Counter

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


class DataFiles(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with open(os.path.join(DATA, "dev.jsonl"), encoding="utf-8") as f:
            cls.items = [json.loads(line) for line in f]
        with open(os.path.join(DATA, "test_manifest.json"), encoding="utf-8") as f:
            cls.manifest = json.load(f)
        with open(os.path.join(DATA, "retired.json"), encoding="utf-8") as f:
            cls.retired = json.load(f)

    def test_manifest_matches_the_public_items(self):
        dev, test = self.manifest["splits"]["dev"], self.manifest["splits"]["test"]
        self.assertEqual(dev["items"], len(self.items))
        self.assertEqual(dev["by_category"], dict(sorted(Counter(i["category"] for i in self.items).items())))
        self.assertEqual({i["version"] for i in self.items}, {self.manifest["version"]})
        self.assertEqual(sum(test["by_category"].values()), test["items"])
        self.assertRegex(test["sha256"], r"^[0-9a-f]{64}$")

    def test_retired_numbers_are_not_in_use(self):
        gone = [r["id"] for r in self.retired]
        self.assertEqual(len(gone), len(set(gone)))
        self.assertFalse(set(gone) & {i["id"] for i in self.items})

    def test_options_are_consecutive_and_hold_the_answer(self):
        for i in self.items:
            if i["answer"]["type"] == "choice":
                letters = "".join(i["answer"]["options"])
                self.assertTrue("ABCDE".startswith(letters) and i["answer"]["value"] in letters, i["id"])
                for letter, text in i["answer"]["options"].items():
                    self.assertIn(f"\n{letter}. {text}", i["question"], i["id"])


if __name__ == "__main__":
    unittest.main()
