import csv
import shutil
import unittest
from pathlib import Path

from scripts.summarize_failure_review import summarize, validate


FIELDS = [
    "review_order", "sample_id", "stratum", "experiment_pool", "generator",
    "reviewer_id", "primary_category", "secondary_categories", "severity",
    "locality", "pixel_verifiable", "blind_visual_note", "revealed_mechanistic_note",
    "reference_score_questionable",
]


class SummarizeFailureReviewTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_summarize_failure_review"
        shutil.rmtree(self.temp, ignore_errors=True); self.temp.mkdir(parents=True)
        self.reference = self.temp / "reference.csv"
        reference_fields = ["review_order", "sample_id", "stratum", "experiment_pool", "generator"]
        reference_rows = [
            ["1", "a", "common", "seen", "g1"],
            ["2", "b", "disagreement", "held", "g2"],
            ["3", "c", "false_positive", "seen", "g1"],
        ]
        self._write(self.reference, reference_fields, reference_rows)

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def _write(self, path, fields, rows):
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.writer(handle); writer.writerow(fields); writer.writerows(rows)

    def annotations(self, name, reviewer, categories, severities):
        path = self.temp / name
        rows = []
        metadata = [("1","a","common","seen","g1"),("2","b","disagreement","held","g2"),("3","c","false_positive","seen","g1")]
        for meta, category, severity in zip(metadata, categories, severities):
            rows.append([*meta, reviewer, category, "", severity, "local", "yes", "note", "mechanism", "uncertain"])
        self._write(path, FIELDS, rows); return path

    def test_one_reviewer_aggregate_contains_no_rows(self):
        path = self.annotations("one.csv", "r1", ["count_or_cardinality","global_scene","global_scene"], ["minor","material","catastrophic"])
        result = summarize(self.reference, [path])
        self.assertEqual(result["reviewer_count"], 1)
        self.assertIsNone(result["inter_reviewer_reliability"])
        self.assertEqual(result["per_reviewer"][0]["primary_category_counts"]["global_scene"], 2)
        self.assertEqual(result["per_reviewer"][0]["reference_score_questionable_counts"]["uncertain"], 3)
        self.assertNotIn("sample_id", str(result))

    def test_two_reviewers_compute_reliability(self):
        one = self.annotations("one.csv", "r1", ["count_or_cardinality","global_scene","global_scene"], ["minor","material","catastrophic"])
        two = self.annotations("two.csv", "r2", ["count_or_cardinality","global_scene","style_or_rendering"], ["minor","catastrophic","catastrophic"])
        reliability = summarize(self.reference, [one, two])["inter_reviewer_reliability"]
        self.assertAlmostEqual(reliability["primary_raw_agreement"], 2/3)
        self.assertAlmostEqual(reliability["severity_raw_agreement"], 2/3)
        self.assertIsNotNone(reliability["primary_cohen_kappa"])
        self.assertIsNotNone(reliability["severity_weighted_kappa"])

    def test_no_clear_failure_uses_not_applicable_fields(self):
        path = self.annotations("none.csv", "r1", ["no_clear_failure", "global_scene", "other"], ["not_applicable", "material", "minor"])
        with path.open(encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        rows[0]["locality"] = "not_applicable"
        rows[0]["pixel_verifiable"] = "not_applicable"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS); writer.writeheader(); writer.writerows(rows)
        validated = validate(self.reference, path)
        self.assertEqual(validated[0]["primary_category"], "no_clear_failure")
        rows[0]["severity"] = "minor"
        with path.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=FIELDS); writer.writeheader(); writer.writerows(rows)
        with self.assertRaisesRegex(ValueError, "no_clear_failure"):
            validate(self.reference, path)

    def test_rejects_incomplete_and_invalid_annotations(self):
        path = self.annotations("bad.csv", "r1", ["not_a_category","global_scene","global_scene"], ["minor","material","catastrophic"])
        with self.assertRaisesRegex(ValueError, "invalid primary_category"):
            validate(self.reference, path)
        with path.open(encoding="utf-8") as handle:
            rows = list(csv.reader(handle))[:-1]
        self._write(path, rows[0], rows[1:])
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            validate(self.reference, path)


if __name__ == "__main__":
    unittest.main()
