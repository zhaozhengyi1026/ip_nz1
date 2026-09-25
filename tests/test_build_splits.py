import unittest

from scripts.build_evalmuse_splits import build_splits


def row(prompt, generator, suffix=""):
    return {
        "prompt_id": prompt,
        "prompt": f"prompt {prompt}",
        "img_path": f"{generator}/{prompt}{suffix}.png",
        "total_score": [1, 3, 5],
    }


class SplitBuilderTests(unittest.TestCase):
    def test_prompt_groups_never_cross_development_and_test(self):
        rows = []
        for prompt in [f"p{i}" for i in range(50)]:
            rows.extend([row(prompt, "train"), row(prompt, "holdout")])
        visible, labels, summary = build_splits(rows, "holdout", 0.2, 7)
        development_prompts = {
            item["prompt_group"] for item in visible if item["split"] == "development"
        }
        test_prompts = {
            item["prompt_group"]
            for item in visible
            if item["split"] in {"test_seen_generators", "test_heldout_generator"}
        }
        self.assertFalse(development_prompts & test_prompts)
        self.assertEqual(summary["prompt_overlap_development_test"], 0)
        self.assertEqual(len(visible), len(labels))

    def test_holdout_generator_never_enters_development(self):
        rows = []
        for prompt in [f"p{i}" for i in range(50)]:
            rows.extend([row(prompt, "train"), row(prompt, "holdout")])
        visible, _, _ = build_splits(rows, "holdout", 0.5, 3)
        self.assertFalse(
            any(
                item["generator"] == "holdout" and item["split"] == "development"
                for item in visible
            )
        )

    def test_human_scores_are_separate_and_normalized(self):
        visible, labels, _ = build_splits(
            [row("p1", "train"), row("p1", "holdout")], "holdout", 0.5, 3
        )
        self.assertNotIn("human_score_01", visible[0])
        self.assertEqual(labels[0]["human_score_raw_1_5"], 3.0)
        self.assertEqual(labels[0]["human_score_01"], 0.5)


if __name__ == "__main__":
    unittest.main()
