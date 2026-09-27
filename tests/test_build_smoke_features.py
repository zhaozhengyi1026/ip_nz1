import unittest

from scripts.build_smoke_features import build_feature_rows


def holistic(score, *, prompt="p", generator="g", path="g/p.png"):
    return {
        "prompt_group": prompt,
        "generator": generator,
        "img_path": path,
        "normalized_yes_probability": score,
    }


def atomic(score=0.25, *, prompt="p", generator="g", path="g/p.png"):
    return {
        "prompt_group": prompt,
        "generator": generator,
        "img_path": path,
        "atomic_mean_raw": score,
        "atomic_min_raw": 0.1,
        "atomic_question_count": 3,
        "atomic_invalid_count": 1,
        "atomic_failure_count": 0,
        "coverage_pass": False,
    }


class BuildSmokeFeatureTests(unittest.TestCase):
    def setUp(self):
        self.artifact_1 = {"model_id": "judge-1"}
        self.artifact_2 = {"model_id": "judge-2"}

    def test_computes_raw_features_and_stable_order(self):
        judge_1 = {"b": holistic(0.8), "a": holistic(0.2)}
        judge_2 = {"b": holistic(0.4), "a": holistic(0.6)}
        atomics = {"b": atomic(0.3), "a": atomic(0.1)}
        rows = build_feature_rows(
            self.artifact_1, judge_1, self.artifact_2, judge_2, atomics
        )
        self.assertEqual([row["sample_id"] for row in rows], ["a", "b"])
        self.assertAlmostEqual(rows[0]["holistic_mean_raw_uncalibrated"], 0.4)
        self.assertAlmostEqual(rows[0]["disagreement_raw_uncalibrated"], 0.4)
        self.assertAlmostEqual(rows[0]["discrepancy_raw_uncalibrated"], 0.3)
        self.assertEqual(rows[0]["atomic_question_coverage_pass"], "false")

    def test_rejects_identity_mismatch(self):
        with self.assertRaisesRegex(ValueError, "generator differs"):
            build_feature_rows(
                self.artifact_1,
                {"a": holistic(0.2)},
                self.artifact_2,
                {"a": holistic(0.3, generator="other")},
                {"a": atomic()},
            )

    def test_rejects_non_probability(self):
        with self.assertRaisesRegex(ValueError, "finite probability"):
            build_feature_rows(
                self.artifact_1,
                {"a": holistic(float("nan"))},
                self.artifact_2,
                {"a": holistic(0.3)},
                {"a": atomic()},
            )

    def test_rejects_different_sample_sets(self):
        with self.assertRaisesRegex(ValueError, "sample_id sets differ"):
            build_feature_rows(
                self.artifact_1,
                {"a": holistic(0.2)},
                self.artifact_2,
                {"b": holistic(0.3)},
                {"a": atomic()},
            )

    def test_preserves_atomic_generation_failure_without_fabricated_score(self):
        failed = atomic()
        failed["atomic_mean_raw"] = None
        failed["atomic_min_raw"] = None
        failed["atomic_question_count"] = 0
        failed["atomic_failure_count"] = 1
        rows = build_feature_rows(
            self.artifact_1,
            {"a": holistic(0.2)},
            self.artifact_2,
            {"a": holistic(0.4)},
            {"a": failed},
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["atomic_failure"], "true")
        self.assertEqual(rows[0]["atomic_mean_raw"], "")
        self.assertEqual(rows[0]["discrepancy_raw_uncalibrated"], "")


if __name__ == "__main__":
    unittest.main()
