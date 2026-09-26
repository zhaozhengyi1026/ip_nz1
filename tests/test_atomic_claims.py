import unittest

from scripts.atomic_claims import source_coverage, validate_claims, validate_questions


class AtomicClaimTests(unittest.TestCase):
    def test_validates_exact_spans_and_full_mapping(self):
        prompt = "a red fox above a log"
        claims = validate_claims(
            prompt,
            {
                "claims": [
                    {"id": "c01", "source_text": "red fox", "claim": "A fox is red.", "answer": "Yes", "type": "attribute"},
                    {"id": "c02", "source_text": "above a log", "claim": "The fox is above a log.", "answer": "Yes", "type": "relation"},
                ]
            },
        )
        questions = validate_questions(
            {"questions": [
                {"id": "a01", "claim_id": "c01", "question": "Is the fox red?"},
                {"id": "a02", "claim_id": "c02", "question": "Is the fox above a log?"},
            ]},
            claims,
        )
        self.assertEqual(questions[0]["answer"], "Yes")
        self.assertEqual(questions[1]["type"], "relation")
        self.assertGreater(source_coverage(prompt, claims)["meaningful_character_coverage"], 0.8)

    def test_rejects_non_verbatim_source(self):
        with self.assertRaisesRegex(ValueError, "exact prompt substring"):
            validate_claims(
                "a scarlet fox",
                {"claims": [{"id": "c01", "source_text": "red fox", "claim": "A fox is red.", "answer": "Yes", "type": "attribute"}]},
            )

    def test_rejects_duplicate_or_missing_claim_mapping(self):
        claims = validate_claims(
            "cat and dog",
            {"claims": [
                {"id": "c01", "source_text": "cat", "claim": "There is a cat.", "answer": "Yes", "type": "object"},
                {"id": "c02", "source_text": "dog", "claim": "There is a dog.", "answer": "Yes", "type": "object"},
            ]},
        )
        with self.assertRaisesRegex(ValueError, "mapped more than once"):
            validate_questions(
                {"questions": [
                    {"id": "a01", "claim_id": "c01", "question": "Is there a cat?"},
                    {"id": "a02", "claim_id": "c01", "question": "Is a cat visible?"},
                ]},
                claims,
            )


if __name__ == "__main__":
    unittest.main()
