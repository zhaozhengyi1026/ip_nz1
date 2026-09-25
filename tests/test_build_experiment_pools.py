import unittest

from scripts.build_experiment_pools import build_pools


def item(sample_id, prompt, generator, split):
    return {
        "sample_id": sample_id,
        "prompt_group": prompt,
        "prompt": prompt,
        "generator": generator,
        "img_path": f"{generator}/{sample_id}.png",
        "split": split,
    }


class ExperimentPoolTests(unittest.TestCase):
    def test_builds_prompt_disjoint_paired_pools(self):
        manifest = []
        for index in range(5):
            manifest.extend(
                [
                    item(f"d{index}a", f"d{index}", "g1", "development"),
                    item(f"d{index}b", f"d{index}", "g2", "development"),
                ]
            )
        for index in range(10):
            manifest.extend(
                [
                    item(f"t{index}a", f"t{index}", "g1", "test_seen_generators"),
                    item(f"t{index}b", f"t{index}", "g2", "test_seen_generators"),
                    item(f"t{index}h", f"t{index}", "held", "test_heldout_generator"),
                ]
            )
        labels = [{"sample_id": row["sample_id"], "human_score_01": "0.5"} for row in manifest]
        output, output_labels, summary = build_pools(manifest, labels, 4, 8, 3, 9)
        self.assertEqual(summary["pool_counts"]["development"], 4)
        self.assertEqual(summary["pool_counts"]["test_seen_generators"], 8)
        self.assertEqual(summary["pool_counts"]["test_heldout_generator"], 3)
        self.assertEqual(summary["heldout_paired_prompt_count"], 3)
        self.assertEqual(summary["development_test_prompt_overlap"], 0)
        self.assertEqual({row["sample_id"] for row in output}, {row["sample_id"] for row in output_labels})


if __name__ == "__main__":
    unittest.main()
