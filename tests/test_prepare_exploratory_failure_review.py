import csv
import shutil
import unittest
from pathlib import Path

from scripts.prepare_exploratory_failure_review import prepare


class PrepareExploratoryFailureReviewTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.root = root
        self.temp = root / "Temp" / "test_prepare_exploratory_failure_review"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_real_aggregate_inputs_produce_fixed_shortfall(self):
        artifacts = self.root / "research" / "artifacts"
        required = [
            artifacts / "evalmuse_test_2600_calibrated_automatic_features.csv",
            artifacts / "evalmuse_test_2600_manifest.csv",
            artifacts / "evalmuse_test_2600_hidden_labels.csv",
            artifacts / "evalmuse_test_2600_selection_freeze.json",
            artifacts / "evalmuse_test_2600_calibration_application_receipt.json",
        ]
        if not all(path.is_file() for path in required):
            self.skipTest("private formal row-level artifacts are unavailable")
        output = self.temp / "review_hidden_labels.csv"
        kwargs = dict(
            feature_path=artifacts / "evalmuse_test_2600_calibrated_automatic_features.csv",
            manifest_path=artifacts / "evalmuse_test_2600_manifest.csv",
            label_path=artifacts / "evalmuse_test_2600_hidden_labels.csv",
            freeze_path=artifacts / "evalmuse_test_2600_selection_freeze.json",
            application_receipt_path=artifacts / "evalmuse_test_2600_calibration_application_receipt.json",
            output_path=output,
        )
        first = prepare(**kwargs)
        with output.open(newline="", encoding="utf-8") as handle:
            first_rows = list(csv.DictReader(handle))
        second = prepare(**kwargs)
        with output.open(newline="", encoding="utf-8") as handle:
            second_rows = list(csv.DictReader(handle))
        self.assertEqual(len(first_rows), 64)
        self.assertEqual(first["selected_counts"]["discrepancy_unique_true_positive"], 4)
        self.assertEqual([r["sample_id"] for r in first_rows], [r["sample_id"] for r in second_rows])
        self.assertEqual(first["output_sha256"], second["output_sha256"])

    def test_requires_hidden_label_filename(self):
        artifacts = self.root / "research" / "artifacts"
        with self.assertRaisesRegex(ValueError, "must contain hidden_labels"):
            prepare(
                feature_path=artifacts / "evalmuse_test_2600_calibrated_automatic_features.csv",
                manifest_path=artifacts / "evalmuse_test_2600_manifest.csv",
                label_path=artifacts / "evalmuse_test_2600_hidden_labels.csv",
                freeze_path=artifacts / "evalmuse_test_2600_selection_freeze.json",
                application_receipt_path=artifacts / "evalmuse_test_2600_calibration_application_receipt.json",
                output_path=self.temp / "unsafe.csv",
            )


if __name__ == "__main__":
    unittest.main()
