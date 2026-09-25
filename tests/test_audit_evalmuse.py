import unittest

from scripts.audit_evalmuse import (
    audit,
    build_pilot,
    generator_from_path,
    split_blind_manifest,
)


def row(prompt_id, generator, score=3, suffix=""):
    return {
        "prompt_id": prompt_id,
        "prompt": f"prompt {prompt_id}",
        "img_path": f"{generator}/{prompt_id}{suffix}.png",
        "total_score": [score, score, score],
        "element_score": {"object": [1, 1, 1]},
    }


class EvalMuseAuditTests(unittest.TestCase):
    def test_generator_parsing_accepts_both_separators(self):
        self.assertEqual(generator_from_path("SDXL/001.png"), "SDXL")
        self.assertEqual(generator_from_path("SDXL\\001.png"), "SDXL")

    def test_audit_counts_multiple_images_per_prompt_generator(self):
        rows = [row("p1", "g1"), row("p1", "g1", suffix="-2"), row("p1", "g2")]
        report = audit(rows)
        self.assertEqual(report["rows"], 3)
        self.assertEqual(report["unique_prompt_groups"], 1)
        self.assertEqual(report["additional_images_within_prompt_generator_groups"], 1)

    def test_pilot_prioritizes_distinct_prompt_groups(self):
        rows = []
        for prompt_id in ("p1", "p2", "p3"):
            rows.extend([row(prompt_id, "g1"), row(prompt_id, "g2")])
        pilot = build_pilot(rows, size=3, seed=7, holdout_generator=None, max_per_prompt=2)
        self.assertEqual(len({item["prompt_group"] for item in pilot}), 3)

    def test_holdout_generator_is_excluded(self):
        rows = [row("p1", "train"), row("p2", "heldout")]
        pilot = build_pilot(rows, size=2, seed=7, holdout_generator="heldout", max_per_prompt=1)
        self.assertEqual({item["generator"] for item in pilot}, {"train"})

    def test_hidden_labels_are_not_in_visible_manifest(self):
        pilot = build_pilot([row("p1", "g1")], 1, 7, None, 1)
        visible, labels = split_blind_manifest(pilot)
        self.assertNotIn("human_score_01", visible[0])
        self.assertIn("human_score_01", labels[0])
        self.assertEqual(labels[0]["human_score_01"], 0.5)
        self.assertEqual(visible[0]["sample_id"], labels[0]["sample_id"])


if __name__ == "__main__":
    unittest.main()
