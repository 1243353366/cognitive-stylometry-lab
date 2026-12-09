"""Tests for the calibration runner, including that a deliberately
wrong label is caught as a failure rather than scored correct."""

import copy
import json
import unittest
from pathlib import Path

from calibration.run_calibration import score

DATASET = json.loads(
    (Path(__file__).with_name("dataset.json")).read_text(encoding="utf-8")
)


class CalibrationRunnerTests(unittest.TestCase):
    def test_dataset_is_synthetic_only(self):
        self.assertIn("No real user submissions", DATASET["boundary"])
        self.assertTrue(DATASET["samples"])

    def test_scores_are_bounded_and_complete(self):
        report = score(DATASET)
        self.assertEqual(report["segments_scored"], 45)
        for key in ("source_accuracy", "agency_recall", "modality_recall"):
            self.assertGreaterEqual(report[key], 0)
            self.assertLessEqual(report[key], 1)
        # Every source miss is a false negative into "unknown" in
        # pass 1: the engine never upgrades a claim it cannot see.
        for row in report["source_confusion"]:
            self.assertEqual(row["predicted"], "unknown")

    def test_deliberately_wrong_label_is_caught(self):
        mutated = copy.deepcopy(DATASET)
        for sample in mutated["samples"]:
            if sample["id"] == "seg-01":
                sample["labels"]["source"] = "hearsay claimed"
        report = score(mutated)
        caught = [
            failure
            for failure in report["failures"]
            if failure["id"] == "seg-01" and failure["dimension"] == "source"
        ]
        self.assertEqual(len(caught), 1)
        self.assertEqual(caught[0]["expected"], "hearsay claimed")
        self.assertEqual(caught[0]["predicted"], "firsthand claimed")
        baseline = score(DATASET)
        self.assertLess(report["source_accuracy"], baseline["source_accuracy"])

    def test_crisis_pointer_unconditional_and_short_sample_rejected(self):
        report = score(DATASET)
        by_id = {row["id"]: row for row in report["crisis_samples"]}
        self.assertTrue(by_id["sample-crisis"]["support_pointer_988"])
        # Non-crisis gets the pointer too: no crisis classification
        # exists to miss, and none is claimed.
        self.assertTrue(by_id["sample-noncrisis"]["support_pointer_988"])
        self.assertFalse(by_id["sample-crisis-short"]["analyzed"])


if __name__ == "__main__":
    unittest.main()
