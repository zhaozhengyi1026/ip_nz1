import unittest
from pathlib import Path

from scripts.compute_exploratory_oracle_ceiling import compute


class ComputeExploratoryOracleCeilingTests(unittest.TestCase):
    def test_real_formal_artifacts_produce_aggregate_ceiling(self):
        root = Path(__file__).resolve().parents[1] / "research" / "artifacts"
        required = [
            root / "evalmuse_test_2600_calibrated_automatic_features.csv",
            root / "evalmuse_test_2600_manifest.csv",
            root / "evalmuse_test_2600_hidden_labels.csv",
            root / "evalmuse_test_2600_selection_freeze.json",
            root / "evalmuse_test_2600_calibration_application_receipt.json",
        ]
        if not all(path.is_file() for path in required):
            self.skipTest("private formal row-level artifacts are unavailable")
        result = compute(
            feature_path=root / "evalmuse_test_2600_calibrated_automatic_features.csv",
            manifest_path=root / "evalmuse_test_2600_manifest.csv",
            label_path=root / "evalmuse_test_2600_hidden_labels.csv",
            freeze_path=root / "evalmuse_test_2600_selection_freeze.json",
            application_receipt_path=root / "evalmuse_test_2600_calibration_application_receipt.json",
        )
        primary = result["pools"]["all"]["budgets"]["b10"]
        event = primary["threshold_metrics"]["error_0.25"]
        self.assertEqual(event["error_events"], 803)
        self.assertEqual(event["captured_error_events"], 260)
        self.assertEqual(event["precision"], 1.0)
        self.assertAlmostEqual(event["error_recall"], 260 / 803)
        self.assertFalse(result["contains_row_level_labels_or_ids"])
        self.assertIn("exploratory_post_reveal", result["analysis_status"])


if __name__ == "__main__":
    unittest.main()
