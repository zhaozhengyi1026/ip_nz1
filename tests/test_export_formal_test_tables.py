import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.export_formal_test_tables import export_tables


class ExportFormalTestTablesTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_export_formal_test_tables"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        artifacts = root / "research" / "artifacts"
        self.paths = [
            artifacts / "evalmuse_test_2600_frozen_selection_evaluation.json",
            artifacts / "evalmuse_test_2600_frozen_comparison_bootstrap.json",
            artifacts / "evalmuse_test_2600_error_structure.json",
        ]

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_exports_only_aggregate_tables(self):
        receipt = export_tables(*self.paths, self.temp)
        self.assertFalse(receipt["contains_row_level_labels"])
        for item in receipt["outputs"].values():
            path = self.temp / item["path"]
            self.assertTrue(path.exists())
            with path.open(newline="", encoding="utf-8") as handle:
                rows = list(csv.DictReader(handle))
            self.assertGreater(len(rows), 0)
            self.assertNotIn("sample_id", rows[0])
        sensitivity = self.temp / receipt["outputs"]["sensitivity"]["path"]
        with sensitivity.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual(len(rows), 486)
        self.assertEqual({row["error_threshold"] for row in rows}, {"0.125", "0.2", "0.25"})
        self.assertEqual({row["agreement_threshold"] for row in rows}, {"0.05", "0.1", "0.2"})

    def test_rejects_unverified_source(self):
        value = json.loads(self.paths[0].read_text(encoding="utf-8"))
        value["selection_freeze_verified_before_labels_read"] = False
        bad = self.temp / "bad.json"
        bad.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not verify"):
            export_tables(bad, self.paths[1], self.paths[2], self.temp)


if __name__ == "__main__":
    unittest.main()
