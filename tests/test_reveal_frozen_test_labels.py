import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.freeze_test_audit_selections import freeze
from scripts.reveal_frozen_test_labels import reveal
from frozen_test_fixture import write_application_receipt


class RevealFrozenTestLabelsTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_reveal_frozen_test_labels"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.features = self.temp / "features.csv"
        fields = [
            "sample_id", "prompt_group", "generator", "judge_1_score",
            "judge_2_score", "audited_score", "disagreement", "complexity",
            "atomic_score", "atomic_risk", "discrepancy", "atomic_failure",
        ]
        with self.features.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for index in range(4):
                writer.writerow({
                    "sample_id": f"s{index}", "prompt_group": f"p{index}",
                    "generator": "g", "judge_1_score": index / 10,
                    "judge_2_score": index / 10, "audited_score": index / 10,
                    "disagreement": 0, "complexity": index + 1,
                    "atomic_score": 1 - index / 12, "atomic_risk": index / 12,
                    "discrepancy": abs(index / 10 - (1 - index / 12)),
                    "atomic_failure": "false",
                })
        self.application_receipt = self.temp / "application.json"
        write_application_receipt(self.application_receipt, self.features, 4)
        self.manifest = self.temp / "manifest.csv"
        self.manifest.write_text(
            "sample_id,experiment_pool\n"
            "s0,test_seen_generators\ns1,test_seen_generators\n"
            "s2,test_heldout_generator\ns3,test_heldout_generator\n",
            encoding="utf-8",
        )
        self.freeze_path = self.temp / "freeze.json"
        frozen = freeze(
            feature_path=self.features, manifest_path=self.manifest,
            calibration_application_receipt_path=self.application_receipt,
        )
        self.freeze_path.write_text(json.dumps(frozen, indent=2) + "\n", encoding="utf-8")
        self.vault = self.temp / "vault.csv"
        self.vault.write_text(
            "sample_id,human_score_raw_1_5,human_score_01,human_rater_count\n"
            "outside,5,1,3\ns3,4,0.75,3\ns1,2,0.25,3\n"
            "s0,1,0,3\ns2,3,0.5,3\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_reveals_only_frozen_ids_after_exact_recomputation(self):
        output = self.temp / "formal_test_hidden_labels.csv"
        receipt = reveal(
            manifest_path=self.manifest, feature_path=self.features,
            selection_freeze_path=self.freeze_path, label_vault_path=self.vault,
            calibration_application_receipt_path=self.application_receipt,
            output_path=output, receipt_path=self.temp / "receipt.json", expected_rows=4,
        )
        with output.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["sample_id"] for row in rows], ["s0", "s1", "s2", "s3"])
        self.assertNotIn("outside", {row["sample_id"] for row in rows})
        self.assertTrue(receipt["test_labels_exported"])
        self.assertTrue(receipt["selection_freeze_verified"])

    def test_rejects_tampered_selection_ids_before_reading_vault(self):
        frozen = json.loads(self.freeze_path.read_text(encoding="utf-8"))
        frozen["pools"]["all"]["budgets"]["b10"]["deterministic"]["combined"] = ["wrong"]
        self.freeze_path.write_text(json.dumps(frozen), encoding="utf-8")
        missing_vault = self.temp / "does-not-exist.csv"
        with self.assertRaisesRegex(ValueError, "does not exactly match"):
            reveal(
                manifest_path=self.manifest, feature_path=self.features,
                selection_freeze_path=self.freeze_path, label_vault_path=missing_vault,
                calibration_application_receipt_path=self.application_receipt,
                output_path=self.temp / "out.csv", receipt_path=self.temp / "receipt.json",
                expected_rows=4,
            )

    def test_rejects_missing_target_label(self):
        self.vault.write_text(
            self.vault.read_text(encoding="utf-8").replace("s2,3,0.5,3\n", ""),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "missing 1 frozen formal-test IDs"):
            reveal(
                manifest_path=self.manifest, feature_path=self.features,
                selection_freeze_path=self.freeze_path, label_vault_path=self.vault,
                calibration_application_receipt_path=self.application_receipt,
                output_path=self.temp / "out.csv", receipt_path=self.temp / "receipt.json",
                expected_rows=4,
            )


if __name__ == "__main__":
    unittest.main()
