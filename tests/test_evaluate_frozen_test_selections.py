import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.evaluate_frozen_test_selections import evaluate_frozen
from scripts.freeze_test_audit_selections import freeze
from frozen_test_fixture import write_application_receipt


class EvaluateFrozenTestSelectionsTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_evaluate_frozen_test_selections"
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
                    "judge_2_score": index / 10 + 0.01,
                    "audited_score": index / 10 + 0.005,
                    "disagreement": 0.01, "complexity": index + 1,
                    "atomic_score": 1 - index / 12, "atomic_risk": index / 12,
                    "discrepancy": abs(index / 10 + 0.005 - (1 - index / 12)),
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
        self.labels = self.temp / "labels.csv"
        self.labels.write_text(
            "sample_id,human_score_01\ns0,1\ns1,0\ns2,1\ns3,0\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_evaluates_exact_frozen_ids_across_all_pools(self):
        result = evaluate_frozen(
            feature_path=self.features, manifest_path=self.manifest,
            selection_freeze_path=self.freeze_path, label_path=self.labels,
            calibration_application_receipt_path=self.application_receipt,
            error_thresholds=(0.25,), agreement_thresholds=(0.10,),
        )
        self.assertTrue(result["selection_freeze_verified_before_labels_read"])
        self.assertEqual(set(result["pools"]), {"all", "seen_generators", "heldout_generator"})
        config = result["pools"]["all"]["budgets"]["b10"]["configurations"][
            "error_0.25__agreement_0.1"
        ]
        self.assertEqual(set(config["deterministic"]), {
            "disagreement", "complexity", "atomic_only", "discrepancy", "combined",
        })
        self.assertEqual(len(config["random"]["per_seed"]), 100)

    def test_tampered_freeze_is_rejected_before_labels_open(self):
        frozen = json.loads(self.freeze_path.read_text(encoding="utf-8"))
        frozen["combined_alpha"] = 0.75
        self.freeze_path.write_text(json.dumps(frozen), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not exactly match"):
            evaluate_frozen(
                feature_path=self.features, manifest_path=self.manifest,
                selection_freeze_path=self.freeze_path,
                calibration_application_receipt_path=self.application_receipt,
                label_path=self.temp / "missing-labels.csv",
            )


if __name__ == "__main__":
    unittest.main()
