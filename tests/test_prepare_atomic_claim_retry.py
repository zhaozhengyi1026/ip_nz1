import unittest

from scripts.atomic_claims import source_coverage, validate_claims, validate_questions
from scripts.prepare_atomic_claim_retry import validate_artifact


class PrepareAtomicClaimRetryTests(unittest.TestCase):
    def setUp(self):
        self.manifest = [
            {"sample_id": "s1", "prompt_group": "g1", "prompt": "red fox"},
            {"sample_id": "s2", "prompt_group": "g2", "prompt": "blue dog"},
        ]
        raw_claim = {
            "id": "c01",
            "source_text": "red fox",
            "claim": "A fox is present.",
            "answer": "Yes",
            "type": "object",
            "visually_verifiable": True,
            "invalid_reason": "",
        }
        claims = validate_claims("red fox", {"claims": [raw_claim]})
        questions = validate_questions(
            {"questions": [{"claim_id": "c01", "question": "Is a fox present?"}]},
            claims,
        )
        self.artifact = {
            "schema_version": 9,
            "records": [
                {
                    "prompt_group": "g1",
                    "prompt": "red fox",
                    "claims": claims,
                    "questions": questions,
                    "source_coverage": source_coverage("red fox", claims),
                }
            ],
            "failures": [
                {"prompt_group": "g2", "prompt": "blue dog", "stage": "claim_repair"}
            ],
        }

    def test_validates_and_selects_only_failure_rows(self):
        rows, report = validate_artifact(self.manifest, self.artifact)
        self.assertEqual([row["prompt_group"] for row in rows], ["g2"])
        self.assertEqual(report["record_count"], 1)
        self.assertEqual(report["failure_count"], 1)
        self.assertTrue(report["question_count_matches_valid_claim_count"])

    def test_rejects_prompt_mismatch(self):
        self.artifact["failures"][0]["prompt"] = "wrong"
        with self.assertRaisesRegex(ValueError, "prompt mismatch"):
            validate_artifact(self.manifest, self.artifact)

    def test_allows_paired_images_and_emits_one_retry_row_per_group(self):
        self.manifest.append(
            {"sample_id": "s3", "prompt_group": "g2", "prompt": "blue dog"}
        )
        rows, report = validate_artifact(self.manifest, self.artifact)
        self.assertEqual([row["prompt_group"] for row in rows], ["g2"])
        self.assertEqual(report["manifest_rows"], 3)
        self.assertEqual(report["manifest_prompt_groups"], 2)

    def test_rejects_conflicting_prompts_within_manifest_group(self):
        self.manifest.append(
            {"sample_id": "s3", "prompt_group": "g2", "prompt": "green dog"}
        )
        with self.assertRaisesRegex(ValueError, "conflicting prompts"):
            validate_artifact(self.manifest, self.artifact)


if __name__ == "__main__":
    unittest.main()
