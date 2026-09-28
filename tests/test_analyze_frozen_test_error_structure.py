import csv
import json
import shutil
import unittest
from pathlib import Path

from scripts.analyze_frozen_test_error_structure import analyze
from scripts.freeze_test_audit_selections import freeze
from frozen_test_fixture import write_application_receipt


class AnalyzeFrozenTestErrorStructureTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_analyze_frozen_test_error_structure"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.features = self.temp / "features.csv"
        fields = [
            "sample_id", "prompt_group", "judge_1_score", "judge_2_score",
            "generator", "audited_score", "disagreement", "complexity",
            "atomic_score", "atomic_risk", "discrepancy", "atomic_failure",
        ]
        rows = [
            ("s0", "p0", 0.9, 0.9, 0.9, "g1"),
            ("s1", "p0", 0.8, 0.8, 0.8, "held"),
            ("s2", "p1", 0.1, 0.8, 0.45, "g2"),
            ("s3", "p2", 0.2, 0.2, 0.2, "held"),
        ]
        with self.features.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader()
            for index, (sample_id, prompt, s1, s2, audited, generator) in enumerate(rows):
                writer.writerow({
                    "sample_id": sample_id, "prompt_group": prompt,
                    "generator": generator,
                    "judge_1_score": s1, "judge_2_score": s2,
                    "audited_score": audited, "disagreement": abs(s1-s2),
                    "complexity": index + 1, "atomic_score": 0.5,
                    "atomic_risk": 0.5, "discrepancy": abs(audited - 0.5),
                    "atomic_failure": "false",
                })
        self.application_receipt = self.temp / "application.json"
        write_application_receipt(self.application_receipt, self.features, 4)
        self.manifest = self.temp / "manifest.csv"
        with self.manifest.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=["sample_id", "prompt_group", "generator", "experiment_pool"])
            writer.writeheader()
            for index, (sample_id, prompt, _, _, _, generator) in enumerate(rows):
                writer.writerow({
                    "sample_id": sample_id, "prompt_group": prompt, "generator": generator,
                    "experiment_pool": "test_seen_generators" if index in {0, 2} else "test_heldout_generator",
                })
        self.freeze_path = self.temp / "freeze.json"
        self.freeze_path.write_text(
            json.dumps(freeze(
                feature_path=self.features, manifest_path=self.manifest,
                calibration_application_receipt_path=self.application_receipt,
            ), indent=2) + "\n",
            encoding="utf-8",
        )
        self.labels = self.temp / "labels.csv"
        self.labels.write_text(
            "sample_id,human_score_01\ns0,0\ns1,0\ns2,0.5\ns3,0.2\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_reports_agreement_common_errors_correlations_and_slices(self):
        result = analyze(
            feature_path=self.features, manifest_path=self.manifest,
            selection_freeze_path=self.freeze_path, label_path=self.labels,
            calibration_application_receipt_path=self.application_receipt,
        )
        overall = result["pools"]["all"]
        primary = overall["configurations"]["error_0.25__agreement_0.1"]
        self.assertEqual(overall["unique_prompt_groups"], 3)
        self.assertEqual(primary["error_events"], 2)
        self.assertEqual(primary["agreement_region_error_events"], 2)
        self.assertEqual(primary["common_error_events"], 2)
        self.assertEqual(set(overall["primary_generator_slices"]), {"g1", "g2", "held"})

    def test_rejects_tampered_freeze_before_labels_open(self):
        value = json.loads(self.freeze_path.read_text(encoding="utf-8"))
        value["combined_alpha"] = 0.5
        self.freeze_path.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not exactly match"):
            analyze(
                feature_path=self.features, manifest_path=self.manifest,
                selection_freeze_path=self.freeze_path,
                calibration_application_receipt_path=self.application_receipt,
                label_path=self.temp / "missing.csv",
            )


if __name__ == "__main__":
    unittest.main()
