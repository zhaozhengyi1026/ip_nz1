import unittest

from scripts.bootstrap_audit_difference import bootstrap_differences
from scripts.evaluate_audit_selection import evaluate
from scripts.select_for_audit import percentile_ranks, select
from scripts.summarize_random_baseline import summarize_random


def feature(
    sample_id,
    disagreement,
    discrepancy,
    audited_score=0.0,
    judge_1_score=None,
    judge_2_score=None,
):
    if judge_1_score is None:
        judge_1_score = audited_score
    if judge_2_score is None:
        judge_2_score = audited_score
    return {
        "sample_id": sample_id,
        "disagreement": str(disagreement),
        "discrepancy": str(discrepancy),
        "complexity": "1",
        "atomic_risk": str(discrepancy),
        "audited_score": str(audited_score),
        "judge_1_score": str(judge_1_score),
        "judge_2_score": str(judge_2_score),
        "atomic_failure": "false",
    }


class SelectionTests(unittest.TestCase):
    def test_percentile_ranks_average_ties(self):
        self.assertEqual(percentile_ranks([1, 1, 3]), [0.25, 0.25, 1.0])

    def test_disagreement_selects_largest_values(self):
        rows = [feature("a", 0.1, 0.9), feature("b", 0.8, 0.1)]
        result = select(rows, "disagreement", budget=1, seed=1, alpha=0.5)
        self.assertEqual(result[0]["sample_id"], "b")

    def test_combined_uses_both_percentile_features(self):
        rows = [
            feature("a", 1.0, 0.0),
            feature("b", 0.0, 1.0),
            feature("c", 0.7, 0.7),
            feature("d", 0.1, 0.1),
        ]
        result = select(rows, "combined", budget=1, seed=1, alpha=0.5)
        self.assertEqual(result[0]["sample_id"], "c")

    def test_random_selection_is_reproducible(self):
        rows = [feature(str(i), i, i) for i in range(10)]
        first = select(rows, "random", budget=4, seed=9, alpha=0.5)
        second = select(rows, "random", budget=4, seed=9, alpha=0.5)
        self.assertEqual(first, second)

    def test_all_methods_share_failure_stratum_without_imputation(self):
        rows = [feature(str(i), i / 10, 1 - i / 10) for i in range(8)]
        for index in (6, 7):
            rows[index]["atomic_failure"] = "true"
            rows[index]["atomic_risk"] = ""
            rows[index]["discrepancy"] = ""
            rows[index]["complexity"] = ""
        selections = [select(rows, method, 4, seed=7, alpha=0.5) for method in (
            "random", "disagreement", "atomic_only", "discrepancy", "combined"
        )]
        failure_ids = [
            {item["sample_id"] for item in selection if item["selection_stratum"] == "atomic_failure"}
            for selection in selections
        ]
        self.assertTrue(all(ids == failure_ids[0] for ids in failure_ids))
        self.assertEqual(len(failure_ids[0]), 1)


class EvaluationTests(unittest.TestCase):
    def test_metrics_use_entire_pool_denominators(self):
        features = {
            "a": feature("a", 0, 0, audited_score=0.0),
            "b": feature("b", 0, 0, audited_score=0.0),
            "c": feature("c", 0, 0, audited_score=0.0),
        }
        labels = {
            "a": {"sample_id": "a", "human_score_01": "1.0"},
            "b": {"sample_id": "b", "human_score_01": "0.6"},
            "c": {"sample_id": "c", "human_score_01": "0.1"},
        }
        selected = {"a": {"sample_id": "a"}}
        result = evaluate(features, labels, selected, threshold=0.5)
        self.assertEqual(result["error_events"], 2)
        self.assertEqual(result["captured_error_events"], 1)
        self.assertEqual(result["error_recall"], 0.5)
        self.assertEqual(result["precision"], 1.0)
        self.assertAlmostEqual(result["captured_error_mass_fraction"], 1.0 / 1.7)

    def test_threshold_is_strictly_greater_than(self):
        features = {"a": feature("a", 0, 0, audited_score=0.0)}
        labels = {"a": {"sample_id": "a", "human_score_01": "0.5"}}
        selected = {"a": {"sample_id": "a"}}
        result = evaluate(features, labels, selected, threshold=0.5)
        self.assertEqual(result["error_events"], 0)
        self.assertIsNone(result["error_recall"])

    def test_common_error_requires_agreement_both_wrong_and_same_direction(self):
        features = {
            "common": feature("common", 0.05, 0, 0.825, 0.8, 0.85),
            "opposite": feature("opposite", 0.6, 0, 0.5, 0.2, 0.8),
            "one_right": feature("one_right", 0.1, 0, 0.75, 0.7, 0.8),
        }
        labels = {
            "common": {"sample_id": "common", "human_score_01": "0.2"},
            "opposite": {"sample_id": "opposite", "human_score_01": "0.5"},
            "one_right": {"sample_id": "one_right", "human_score_01": "0.65"},
        }
        selected = {"common": {"sample_id": "common"}}
        result = evaluate(features, labels, selected, 0.2, agreement_threshold=0.15)
        self.assertEqual(result["agreement_region_size"], 2)
        self.assertEqual(result["common_error_events"], 1)
        self.assertEqual(result["captured_common_error_events"], 1)
        self.assertEqual(result["common_error_recall"], 1.0)


class BootstrapTests(unittest.TestCase):
    def test_prompt_cluster_bootstrap_reports_paired_difference(self):
        features = {
            "a": {**feature("a", 0, 0, 0), "prompt_group": "p1"},
            "b": {**feature("b", 0, 0, 0), "prompt_group": "p1"},
            "c": {**feature("c", 0, 0, 0), "prompt_group": "p2"},
            "d": {**feature("d", 0, 0, 0), "prompt_group": "p2"},
        }
        labels = {
            "a": {"sample_id": "a", "human_score_01": "1"},
            "b": {"sample_id": "b", "human_score_01": "0"},
            "c": {"sample_id": "c", "human_score_01": "1"},
            "d": {"sample_id": "d", "human_score_01": "0"},
        }
        result = bootstrap_differences(
            features,
            labels,
            selection_a={"a", "c"},
            selection_b={"b", "d"},
            threshold=0.5,
            replicates=100,
            seed=3,
        )
        recall = result["metrics"]["error_recall"]
        self.assertEqual(result["cluster_count"], 2)
        self.assertEqual(recall["difference_a_minus_b"], 1.0)
        self.assertEqual(recall["ci95_low"], 1.0)
        self.assertEqual(recall["ci95_high"], 1.0)


class RandomBaselineTests(unittest.TestCase):
    def test_random_summary_keeps_seed_variation_separate(self):
        rows = [
            {**feature(str(index), 0, 0, 0), "prompt_group": f"p{index}"}
            for index in range(10)
        ]
        labels = {
            str(index): {
                "sample_id": str(index),
                "human_score_01": "1" if index < 5 else "0",
            }
            for index in range(10)
        }
        result = summarize_random(rows, labels, 2, [0, 1, 2], 0.5, None)
        self.assertEqual(result["seed_count"], 3)
        self.assertEqual(len(result["per_seed"]), 3)
        self.assertEqual(result["summary"]["error_recall"]["valid_seeds"], 3)


if __name__ == "__main__":
    unittest.main()
