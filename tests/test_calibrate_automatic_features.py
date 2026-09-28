import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.calibrate_automatic_features import write_calibrated_bundle
from scripts.validate_automatic_features import validate_rows


class CalibrationTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_calibrate_automatic_features"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.raw = self.temp / "raw.csv"
        self.labels = self.temp / "labels.csv"
        fields = [
            "sample_id", "prompt_group", "generator", "img_path",
            "judge_1_model", "judge_1_revision", "judge_1_score_raw",
            "judge_2_model", "judge_2_revision", "judge_2_score_raw",
            "holistic_mean_raw_uncalibrated", "disagreement_raw_uncalibrated",
            "holistic_failure_judge_1", "holistic_failure_judge_2",
            "atomic_model", "atomic_revision", "atomic_mean_raw", "atomic_min_raw",
            "atomic_question_count", "atomic_invalid_count", "atomic_failure_count",
            "atomic_failure", "atomic_question_coverage_pass",
        ]
        rows = []
        labels = []
        for index in range(20):
            failure = index == 3
            score = index / 19
            rows.append({
                "sample_id": f"s{index:02d}", "prompt_group": f"p{index:02d}",
                "generator": "g", "img_path": f"g/{index}.png",
                "judge_1_model": "j1", "judge_1_revision": "r1",
                "judge_1_score_raw": score,
                "judge_2_model": "j2", "judge_2_revision": "r2",
                "judge_2_score_raw": 1 - score,
                "holistic_mean_raw_uncalibrated": .5,
                "disagreement_raw_uncalibrated": abs(2 * score - 1),
                "holistic_failure_judge_1": "false", "holistic_failure_judge_2": "false",
                "atomic_model": "a", "atomic_revision": "ar",
                "atomic_mean_raw": "" if failure else score,
                "atomic_min_raw": "" if failure else score,
                "atomic_question_count": 0 if failure else 2,
                "atomic_invalid_count": 0, "atomic_failure_count": 1 if failure else 0,
                "atomic_failure": str(failure).lower(),
                "atomic_question_coverage_pass": "" if failure else "true",
            })
            labels.append({"sample_id": f"s{index:02d}", "human_score_01": score})
        with self.raw.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader(); writer.writerows(rows)
        with self.labels.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["sample_id", "human_score_01"])
            writer.writeheader(); writer.writerows(labels)

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_calibrates_without_writing_labels_and_preserves_failure(self):
        output, receipt = self.temp / "features.csv", self.temp / "receipt.json"
        result = write_calibrated_bundle(
            raw_path=self.raw, labels_path=self.labels, output_path=output,
            receipt_path=receipt, folds=5, seed=6910, expected_rows=20,
        )
        with output.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertNotIn("human_score_01", rows[0])
        self.assertEqual(rows[3]["atomic_failure"], "true")
        self.assertEqual(rows[3]["atomic_score"], "")
        self.assertEqual(result["atomic_failure_rows"], 1)
        self.assertTrue(result["human_labels_read"])
        self.assertFalse(result["human_labels_written_to_features"])
        self.assertTrue(validate_rows(rows)["valid"])
        self.assertEqual(json.loads(receipt.read_text())["rows"], 20)

    def test_rejects_label_id_mismatch(self):
        with self.labels.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        rows[-1]["sample_id"] = "unknown"
        with self.labels.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["sample_id", "human_score_01"])
            writer.writeheader(); writer.writerows(rows)
        with self.assertRaisesRegex(ValueError, "identical sample IDs"):
            write_calibrated_bundle(
                raw_path=self.raw, labels_path=self.labels,
                output_path=self.temp / "out.csv", receipt_path=self.temp / "receipt.json",
                folds=5, expected_rows=20,
            )


if __name__ == "__main__":
    unittest.main()
