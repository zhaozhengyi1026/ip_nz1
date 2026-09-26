import unittest

from scripts.build_replacement_development import build_replacement


class ReplacementDevelopmentTests(unittest.TestCase):
    def test_excludes_contaminated_prompts_and_balances_generators(self):
        manifest = []
        for prompt in ("bad", "p1", "p2", "p3"):
            for generator in ("g1", "g2"):
                manifest.append(
                    {
                        "sample_id": f"{prompt}-{generator}",
                        "prompt_group": prompt,
                        "prompt": prompt,
                        "generator": generator,
                        "img_path": f"{generator}/{prompt}.png",
                        "split": "development",
                    }
                )
        rows, summary = build_replacement(
            manifest,
            [{"prompt_group": "bad"}],
            target=3,
            seed=17,
        )
        self.assertEqual(len(rows), 3)
        self.assertNotIn("bad", {row["prompt_group"] for row in rows})
        self.assertEqual(len({row["prompt_group"] for row in rows}), 3)
        self.assertEqual(summary["prompt_overlap_with_contaminated"], 0)
        self.assertFalse(summary["selection_used_human_labels"])


if __name__ == "__main__":
    unittest.main()
