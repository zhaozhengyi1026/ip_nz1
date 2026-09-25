import unittest

from scripts.audit_experiment_pools import audit_pools
from scripts.build_smoke_manifest import build_smoke


def item(sample_id, prompt, generator, pool, paired="false"):
    return {
        "sample_id": sample_id,
        "prompt_group": prompt,
        "generator": generator,
        "experiment_pool": pool,
        "paired_holdout_prompt": paired,
    }


class PoolAuditAndSmokeTests(unittest.TestCase):
    def test_postfreeze_audit_computes_matched_difference(self):
        manifest = [
            item("s", "p", "seen", "test_seen_generators", "true"),
            item("h", "p", "hold", "test_heldout_generator", "true"),
        ]
        labels = [
            {"sample_id": "s", "human_score_01": "0.25", "human_rater_count": "3"},
            {"sample_id": "h", "human_score_01": "0.75", "human_rater_count": "3"},
        ]
        report = audit_pools(manifest, labels)
        self.assertEqual(report["complete_prompt_matched_holdout_pairs"], 1)
        self.assertEqual(report["holdout_minus_seen_human_score_01"]["mean"], 0.5)

    def test_smoke_manifest_has_three_pairs_and_four_development_generators(self):
        rows = []
        for index in range(3):
            prompt = f"t{index}"
            rows.extend(
                [
                    item(f"s{index}", prompt, f"seen{index}", "test_seen_generators", "true"),
                    item(f"h{index}", prompt, "hold", "test_heldout_generator", "true"),
                ]
            )
        for index in range(4):
            rows.append(item(f"d{index}", f"d{index}", f"dev{index}", "development"))
        smoke = build_smoke(rows, 1)
        self.assertEqual(len(smoke), 10)
        self.assertEqual(sum(row["smoke_role"] == "paired_transfer" for row in smoke), 6)
        self.assertEqual(
            len({row["generator"] for row in smoke if row["smoke_role"] == "development_sanity"}),
            4,
        )


if __name__ == "__main__":
    unittest.main()
