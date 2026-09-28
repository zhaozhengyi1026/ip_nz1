import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.extract_development_labels import extract_labels


class ExtractDevelopmentLabelsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_extract_development_labels"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.manifest = self.temp / "manifest.csv"
        self.manifest.write_text(
            "sample_id,prompt_group,generator,img_path\ns2,p2,g,g/2.png\ns1,p1,g,g/1.png\n",
            encoding="utf-8",
        )
        self.vault = self.temp / "vault.csv"
        self.vault.write_text(
            "sample_id,human_score_raw_1_5,human_score_01,human_rater_count\n"
            "test,5,1,3\ns1,2,0.25,3\ns2,4,0.75,3\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_exports_only_manifest_ids_in_manifest_order(self):
        output, receipt_path = self.temp / "replacement_hidden_labels.csv", self.temp / "receipt.json"
        receipt = extract_labels(
            manifest_path=self.manifest, label_vault_path=self.vault,
            output_path=output, receipt_path=receipt_path, expected_rows=2,
        )
        with output.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["sample_id"] for row in rows], ["s2", "s1"])
        self.assertNotIn("test", {row["sample_id"] for row in rows})
        self.assertFalse(receipt["test_labels_exported"])
        self.assertEqual(json.loads(receipt_path.read_text())["output_rows"], 2)

    def test_fails_closed_if_target_is_missing(self):
        self.vault.write_text(
            "sample_id,human_score_raw_1_5,human_score_01,human_rater_count\n"
            "s1,2,0.25,3\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "missing 1 frozen development IDs"):
            extract_labels(
                manifest_path=self.manifest, label_vault_path=self.vault,
                output_path=self.temp / "out.csv", receipt_path=self.temp / "receipt.json",
                expected_rows=2,
            )


if __name__ == "__main__":
    unittest.main()
