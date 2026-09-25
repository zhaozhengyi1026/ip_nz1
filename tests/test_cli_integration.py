import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def write_csv(path, fieldnames, rows):
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


class PipelineCliIntegrationTests(unittest.TestCase):
    def test_selection_evaluation_bootstrap_and_random_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            work = Path(directory)
            feature_fields = [
                "sample_id",
                "prompt_group",
                "audited_score",
                "judge_1_score",
                "judge_2_score",
                "disagreement",
                "discrepancy",
                "complexity",
                "atomic_risk",
            ]
            feature_rows = []
            label_rows = []
            for index in range(10):
                feature_rows.append(
                    {
                        "sample_id": f"s{index}",
                        "prompt_group": f"p{index // 2}",
                        "audited_score": 0.9 if index < 5 else 0.1,
                        "judge_1_score": 0.88 if index < 5 else 0.12,
                        "judge_2_score": 0.92 if index < 5 else 0.08,
                        "disagreement": 0.04,
                        "discrepancy": 1.0 - index / 10,
                        "complexity": index + 1,
                        "atomic_risk": 1.0 - index / 10,
                    }
                )
                label_rows.append(
                    {
                        "sample_id": f"s{index}",
                        "human_score_01": 0.0 if index < 5 else 0.1,
                    }
                )
            features = work / "features.csv"
            labels = work / "labels.csv"
            write_csv(features, feature_fields, feature_rows)
            write_csv(labels, ["sample_id", "human_score_01"], label_rows)

            discrepancy = work / "discrepancy.csv"
            random_selection = work / "random.csv"
            evaluation = work / "evaluation.json"
            bootstrap = work / "bootstrap.json"
            random_summary = work / "random-summary.json"

            commands = [
                [
                    sys.executable,
                    "scripts/select_for_audit.py",
                    str(features),
                    "--method",
                    "discrepancy",
                    "--budget-fraction",
                    "0.2",
                    "--output",
                    str(discrepancy),
                ],
                [
                    sys.executable,
                    "scripts/select_for_audit.py",
                    str(features),
                    "--method",
                    "random",
                    "--budget",
                    "2",
                    "--output",
                    str(random_selection),
                ],
                [
                    sys.executable,
                    "scripts/evaluate_audit_selection.py",
                    "--features",
                    str(features),
                    "--labels",
                    str(labels),
                    "--selection",
                    str(discrepancy),
                    "--error-threshold",
                    "0.25",
                    "--agreement-threshold",
                    "0.1",
                    "--output",
                    str(evaluation),
                ],
                [
                    sys.executable,
                    "scripts/bootstrap_audit_difference.py",
                    "--features",
                    str(features),
                    "--labels",
                    str(labels),
                    "--selection-a",
                    str(discrepancy),
                    "--selection-b",
                    str(random_selection),
                    "--error-threshold",
                    "0.25",
                    "--replicates",
                    "20",
                    "--output",
                    str(bootstrap),
                ],
                [
                    sys.executable,
                    "scripts/summarize_random_baseline.py",
                    "--features",
                    str(features),
                    "--labels",
                    str(labels),
                    "--budget",
                    "2",
                    "--num-seeds",
                    "5",
                    "--error-threshold",
                    "0.25",
                    "--output",
                    str(random_summary),
                ],
            ]
            for command in commands:
                subprocess.run(command, cwd=ROOT, check=True, capture_output=True, text=True)

            self.assertEqual(json.loads(evaluation.read_text())["budget"], 2)
            self.assertEqual(json.loads(bootstrap.read_text())["replicates"], 20)
            self.assertEqual(json.loads(random_summary.read_text())["seed_count"], 5)


if __name__ == "__main__":
    unittest.main()
