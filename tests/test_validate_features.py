import unittest

from scripts.validate_automatic_features import validate_rows


def valid_row(sample_id="a"):
    return {
        "sample_id": sample_id,
        "prompt_group": "p1",
        "generator": "g1",
        "judge_1_score": "0.8",
        "judge_2_score": "0.6",
        "audited_score": "0.7",
        "disagreement": "0.2",
        "atomic_score": "0.4",
        "atomic_risk": "0.6",
        "discrepancy": "0.3",
        "complexity": "4",
        "atomic_failure": "false",
    }


class AutomaticFeatureValidationTests(unittest.TestCase):
    def test_valid_consistent_row(self):
        report = validate_rows([valid_row()])
        self.assertTrue(report["valid"])
        self.assertEqual(report["mismatch_counts"], {})

    def test_detects_arithmetic_mismatch(self):
        row = valid_row()
        row["discrepancy"] = "0.1"
        report = validate_rows([row])
        self.assertFalse(report["valid"])
        self.assertEqual(report["mismatch_counts"]["discrepancy_mismatch"], 1)

    def test_rejects_human_label_fields(self):
        row = valid_row()
        row["human_score_01"] = "0.5"
        with self.assertRaisesRegex(ValueError, "forbidden"):
            validate_rows([row])

    def test_rejects_duplicate_ids(self):
        with self.assertRaisesRegex(ValueError, "unique"):
            validate_rows([valid_row(), valid_row()])

    def test_atomic_failure_requires_blank_atomic_features(self):
        row = valid_row()
        row["atomic_failure"] = "true"
        for field in ("atomic_score", "atomic_risk", "discrepancy", "complexity"):
            row[field] = ""
        report = validate_rows([row])
        self.assertTrue(report["valid"])
        self.assertEqual(report["atomic_failure_rows"], 1)

    def test_atomic_failure_rejects_fabricated_atomic_score(self):
        row = valid_row()
        row["atomic_failure"] = "true"
        row["atomic_risk"] = row["discrepancy"] = row["complexity"] = ""
        report = validate_rows([row])
        self.assertFalse(report["valid"])
        self.assertEqual(report["mismatch_counts"]["atomic_score_present_on_atomic_failure"], 1)


if __name__ == "__main__":
    unittest.main()
