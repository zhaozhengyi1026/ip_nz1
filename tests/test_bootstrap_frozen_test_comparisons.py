import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.bootstrap_frozen_test_comparisons import run_bootstraps
from scripts.freeze_test_audit_selections import freeze
from frozen_test_fixture import write_application_receipt


class BootstrapFrozenTestComparisonsTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_bootstrap_frozen_test_comparisons"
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
                    "sample_id": f"s{index}", "prompt_group": f"p{index // 2}",
                    "generator": "g", "judge_1_score": index / 10,
                    "judge_2_score": index / 10, "audited_score": index / 10,
                    "disagreement": 0, "complexity": index + 1,
                    "atomic_score": 1 - index / 12, "atomic_risk": index / 12,
                    "discrepancy": abs(index / 10 - (1 - index / 12)),
                    "atomic_failure": "false",
                })
        self.application_receipt = self.temp / "application.json"
        write_application_receipt(self.application_receipt, self.features, 6)
        self.manifest = self.temp / "manifest.csv"
        self.manifest.write_text(
            "sample_id,experiment_pool\n"
            "s0,test_seen_generators\ns1,test_heldout_generator\n"
            "s2,test_seen_generators\ns3,test_heldout_generator\n"
            "s4,test_seen_generators\ns5,test_heldout_generator\n",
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
            "sample_id,human_score_01\ns0,1\ns1,0\ns2,1\ns3,0\ns4,1\ns5,0\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_runs_preregistered_comparisons_for_all_pools_and_budgets(self):
        result = run_bootstraps(
            feature_path=self.features, manifest_path=self.manifest,
            selection_freeze_path=self.freeze_path, label_path=self.labels,
            calibration_application_receipt_path=self.application_receipt,
            replicates=20,
        )
        self.assertEqual(result["replicates"], 20)
        self.assertEqual(set(result["pools"]), {"all", "seen_generators", "heldout_generator"})
        comparisons = result["pools"]["all"]["budgets"]["b10"]["comparisons"]
        self.assertEqual(set(comparisons), {"combined_vs_discrepancy", "combined_vs_disagreement"})
        self.assertEqual(comparisons["combined_vs_discrepancy"]["cluster_count"], 3)

    def test_rejects_tampered_freeze_before_labels_open(self):
        frozen = json.loads(self.freeze_path.read_text(encoding="utf-8"))
        frozen["random_seeds"] = [1]
        self.freeze_path.write_text(json.dumps(frozen), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not exactly match"):
            run_bootstraps(
                feature_path=self.features, manifest_path=self.manifest,
                selection_freeze_path=self.freeze_path,
                calibration_application_receipt_path=self.application_receipt,
                label_path=self.temp / "missing.csv", replicates=2,
            )


if __name__ == "__main__":
    unittest.main()
