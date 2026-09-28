import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.apply_frozen_calibration import apply_frozen
from scripts.calibrate_automatic_features import write_calibrated_bundle
from scripts.validate_automatic_features import validate_rows
from tests import test_calibrate_automatic_features as calibration_fixture


class ApplyFrozenCalibrationTests(unittest.TestCase):
    def setUp(self):
        self.fixture = calibration_fixture.CalibrationTests(
            methodName="test_calibrates_without_writing_labels_and_preserves_failure"
        )
        self.fixture.setUp()
        self.temp = self.fixture.temp
        self.calibrated = self.temp / "development_features.csv"
        self.calibration_receipt = self.temp / "calibration_receipt.json"
        write_calibrated_bundle(
            raw_path=self.fixture.raw, labels_path=self.fixture.labels,
            output_path=self.calibrated, receipt_path=self.calibration_receipt,
            folds=5, seed=6910, expected_rows=20,
        )

    def tearDown(self):
        self.fixture.tearDown()

    def test_applies_models_without_labels(self):
        output, receipt_path = self.temp / "test_features.csv", self.temp / "apply_receipt.json"
        receipt = apply_frozen(
            raw_path=self.fixture.raw, calibration_receipt_path=self.calibration_receipt,
            output_path=output, receipt_path=receipt_path, expected_rows=20,
        )
        with output.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertTrue(validate_rows(rows)["valid"])
        self.assertFalse(receipt["human_labels_read"])
        self.assertNotIn("human_score_01", rows[0])
        self.assertEqual(rows[3]["atomic_score"], "")

    def test_rejects_non_frozen_receipt(self):
        value = json.loads(self.calibration_receipt.read_text())
        value["human_labels_written_to_features"] = True
        self.calibration_receipt.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "invalid frozen"):
            apply_frozen(
                raw_path=self.fixture.raw, calibration_receipt_path=self.calibration_receipt,
                output_path=self.temp / "out.csv", receipt_path=self.temp / "receipt.json",
                expected_rows=20,
            )


if __name__ == "__main__":
    unittest.main()
