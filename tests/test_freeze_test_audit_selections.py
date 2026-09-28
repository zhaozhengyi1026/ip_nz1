import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.freeze_test_audit_selections import freeze
from frozen_test_fixture import write_application_receipt


class FreezeTestAuditSelectionsTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_freeze_test_audit_selections"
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
            for index in range(6):
                writer.writerow({
                    "sample_id": f"s{index}", "prompt_group": f"p{index}",
                    "generator": "g", "judge_1_score": index / 10,
                    "judge_2_score": index / 10, "audited_score": index / 10,
                    "disagreement": 0,
                    "complexity": index + 1, "atomic_risk": index / 12,
                    "atomic_score": 1 - index / 12,
                    "discrepancy": abs(index / 10 - (1 - index / 12)),
                    "atomic_failure": "false",
                })
        self.application_receipt = self.temp / "application.json"
        write_application_receipt(self.application_receipt, self.features, 6)
        self.manifest = self.temp / "manifest.csv"
        self.manifest.write_text(
            "sample_id,experiment_pool\n"
            "s0,test_seen_generators\ns1,test_seen_generators\n"
            "s2,test_seen_generators\ns3,test_seen_generators\n"
            "s4,test_heldout_generator\ns5,test_heldout_generator\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_freezes_all_pools_methods_budgets_and_random_seeds(self):
        result = freeze(
            feature_path=self.features, manifest_path=self.manifest,
            calibration_application_receipt_path=self.application_receipt,
            budget_fractions=(0.5,), random_seeds=(6910, 6911), alpha=0.25,
        )
        self.assertFalse(result["human_labels_read"])
        self.assertEqual(result["pools"]["all"]["rows"], 6)
        self.assertEqual(result["pools"]["seen_generators"]["rows"], 4)
        self.assertEqual(result["pools"]["heldout_generator"]["rows"], 2)
        heldout = result["pools"]["heldout_generator"]["budgets"]["b50"]
        self.assertEqual(heldout["budget"], 1)
        self.assertEqual(set(heldout["deterministic"]), {
            "disagreement", "complexity", "atomic_only", "discrepancy", "combined",
        })
        self.assertEqual(set(heldout["random"]), {"6910", "6911"})
        self.assertTrue(all(len(ids) == 1 for ids in heldout["deterministic"].values()))
        self.assertTrue(all(len(ids) == 1 for ids in heldout["random"].values()))
        self.assertEqual(
            set(result["analysis_implementation_sha256"]),
            {
                "scripts/select_for_audit.py",
                "scripts/evaluate_audit_selection.py",
                "scripts/bootstrap_audit_difference.py",
                "scripts/evaluate_frozen_test_selections.py",
                "scripts/bootstrap_frozen_test_comparisons.py",
                "scripts/analyze_frozen_test_error_structure.py",
                "scripts/reveal_frozen_test_labels.py",
                "research/development_calibration_protocol_v1.md",
                "research/formal_test_analysis_protocol_v1.md",
            },
        )

    def test_rejects_feature_manifest_id_mismatch(self):
        content = self.manifest.read_text(encoding="utf-8").replace(
            "s5,test_heldout_generator", "missing,test_heldout_generator"
        )
        self.manifest.write_text(content, encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "sample ID mismatch"):
            freeze(
                feature_path=self.features, manifest_path=self.manifest,
                calibration_application_receipt_path=self.application_receipt,
            )

    def test_rejects_label_bearing_manifest(self):
        self.manifest.write_text(
            self.manifest.read_text(encoding="utf-8").replace(
                "sample_id,experiment_pool", "sample_id,experiment_pool,human_score_01"
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "human-label"):
            freeze(
                feature_path=self.features, manifest_path=self.manifest,
                calibration_application_receipt_path=self.application_receipt,
            )

    def test_rejects_mismatched_calibration_application_receipt(self):
        receipt = json.loads(self.application_receipt.read_text(encoding="utf-8"))
        receipt["output_sha256"] = "0" * 64
        self.application_receipt.write_text(json.dumps(receipt), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "application receipt"):
            freeze(
                feature_path=self.features, manifest_path=self.manifest,
                calibration_application_receipt_path=self.application_receipt,
            )

    def test_rejects_arithmetically_invalid_calibrated_features(self):
        with self.features.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        rows[0]["audited_score"] = "0.9"
        with self.features.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader(); writer.writerows(rows)
        write_application_receipt(self.application_receipt, self.features, 6)
        with self.assertRaisesRegex(ValueError, "failed calibrated-feature validation"):
            freeze(
                feature_path=self.features, manifest_path=self.manifest,
                calibration_application_receipt_path=self.application_receipt,
            )


if __name__ == "__main__":
    unittest.main()
