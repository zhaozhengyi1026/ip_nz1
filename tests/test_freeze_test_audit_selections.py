import csv
import shutil
import unittest
from pathlib import Path

from scripts.freeze_test_audit_selections import freeze


class FreezeTestAuditSelectionsTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_freeze_test_audit_selections"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.features = self.temp / "features.csv"
        fields = [
            "sample_id", "disagreement", "complexity", "atomic_risk",
            "discrepancy", "atomic_failure",
        ]
        with self.features.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields)
            writer.writeheader()
            for index in range(6):
                writer.writerow({
                    "sample_id": f"s{index}", "disagreement": index / 10,
                    "complexity": index + 1, "atomic_risk": index / 12,
                    "discrepancy": index / 8, "atomic_failure": "false",
                })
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
            freeze(feature_path=self.features, manifest_path=self.manifest)

    def test_rejects_label_bearing_manifest(self):
        self.manifest.write_text(
            self.manifest.read_text(encoding="utf-8").replace(
                "sample_id,experiment_pool", "sample_id,experiment_pool,human_score_01"
            ),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "human-label"):
            freeze(feature_path=self.features, manifest_path=self.manifest)


if __name__ == "__main__":
    unittest.main()
