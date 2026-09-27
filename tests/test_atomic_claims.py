import unittest

from scripts.atomic_claims import (
    expand_quoted_text_claims,
    source_coverage,
    validate_claims,
    validate_questions,
)


class AtomicClaimTests(unittest.TestCase):
    def test_validates_exact_spans_and_full_mapping(self):
        prompt = "a red fox above a log"
        claims = validate_claims(
            prompt,
            {
                "claims": [
                    {"id": "c01", "source_text": "red fox", "claim": "A fox is red.", "answer": "Yes", "type": "attribute", "visually_verifiable": True, "invalid_reason": ""},
                    {"id": "c02", "source_text": "above a log", "claim": "The fox is above a log.", "answer": "Yes", "type": "relation", "visually_verifiable": True, "invalid_reason": ""},
                ]
            },
        )
        questions = validate_questions(
            {"questions": [
                {"claim_id": "c01", "question": "Is the fox red?"},
                {"claim_id": "c02", "question": "Is the fox above a log?"},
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
                {"claims": [{"id": "c01", "source_text": "red fox", "claim": "A fox is red.", "answer": "Yes", "type": "attribute", "visually_verifiable": True, "invalid_reason": ""}]},
            )

    def test_rejects_duplicate_or_missing_claim_mapping(self):
        claims = validate_claims(
            "cat and dog",
            {"claims": [
                {"id": "c01", "source_text": "cat", "claim": "There is a cat.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
                {"id": "c02", "source_text": "dog", "claim": "There is a dog.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
            ]},
        )
        with self.assertRaisesRegex(ValueError, "must reference c02"):
            validate_questions(
                {"questions": [
                    {"claim_id": "c01", "question": "Is there a cat?"},
                    {"claim_id": "c01", "question": "Is a cat visible?"},
                ]},
                claims,
            )

    def test_invalid_claim_is_retained_but_not_questioned(self):
        claims = validate_claims(
            "a fox, manipulation",
            {"claims": [
                {"id": "c01", "source_text": "a fox", "claim": "A fox is present.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
                {"id": "c02", "source_text": "manipulation", "claim": "The image involves manipulation.", "answer": "Yes", "type": "other", "visually_verifiable": False, "invalid_reason": "Not defined as a pixel-observable condition."},
            ]},
        )
        questions = validate_questions(
            {"questions": [{"claim_id": "c01", "question": "Is there a fox?"}]},
            claims,
        )
        coverage = source_coverage("a fox, manipulation", claims)
        self.assertEqual(len(questions), 1)
        self.assertEqual(coverage["invalid_claim_count"], 1)
        self.assertLess(coverage["valid_claim_meaningful_character_coverage"], 1.0)

    def test_rejects_negated_and_duplicate_normalized_claims(self):
        with self.assertRaisesRegex(ValueError, "explicit negation"):
            validate_claims(
                "no dog",
                {"claims": [{"id": "c01", "source_text": "no dog", "claim": "A dog is not present.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""}]},
            )
        with self.assertRaisesRegex(ValueError, "duplicates"):
            validate_claims(
                "dog and dog",
                {"claims": [
                    {"id": "c01", "source_text": "dog", "claim": "A dog is present.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
                    {"id": "c02", "source_text": "dog", "claim": "A dog is present!", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
                ]},
            )

    def test_quoted_text_requires_presence_and_content_claims(self):
        with self.assertRaisesRegex(ValueError, "separate text-presence"):
            validate_claims(
                "a sign saying 'GO'",
                {"claims": [{"id": "c01", "source_text": "saying 'GO'", "claim": "The sign says GO.", "answer": "Yes", "type": "text", "visually_verifiable": True, "invalid_reason": ""}]},
            )
        initial = validate_claims(
            "a sign saying 'GO'",
            {"claims": [{"id": "c01", "source_text": "saying 'GO'", "claim": "The sign says GO.", "answer": "Yes", "type": "text", "visually_verifiable": True, "invalid_reason": ""}]},
            enforce_semantic_contract=False,
        )
        self.assertEqual(len(initial), 1)

    def test_deterministically_expands_quoted_text_contract(self):
        prompt = "a sign saying 'GO'"
        value = {"claims": [{"id": "c01", "source_text": "saying 'GO'", "claim": "Text is present on the sign.", "answer": "Yes", "type": "text", "visually_verifiable": True, "invalid_reason": ""}]}
        expanded, repairs = expand_quoted_text_claims(prompt, value)
        claims = validate_claims(prompt, expanded)
        self.assertEqual(len(claims), 2)
        self.assertEqual(repairs, ["added exact-text claim for 'GO'"])
        self.assertEqual([claim["id"] for claim in claims], ["c01", "c02"])

    def test_possessive_apostrophes_are_not_quoted_text(self):
        prompt = "officials' badges beside officials' desks"
        value = {"claims": [
            {"id": "c01", "source_text": "officials' badges", "claim": "Officials' badges are present.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
        ]}
        expanded, repairs = expand_quoted_text_claims(prompt, value)
        self.assertEqual(expanded, value)
        self.assertEqual(repairs, [])
        self.assertEqual(len(validate_claims(prompt, expanded)), 1)

    def test_normalizes_safe_text_alias_and_requires_plurality_count(self):
        prompt = "text 'GO'"
        value = {"claims": [
            {"id": "c01", "source_text": "text 'GO'", "claim": "Visible text is present.", "answer": "Yes", "type": "text_presence", "visually_verifiable": True, "invalid_reason": ""},
            {"id": "c02", "source_text": "'GO'", "claim": "The visible text reads 'GO'.", "answer": "Yes", "type": "text_content", "visually_verifiable": True, "invalid_reason": ""},
        ]}
        expanded, repairs = expand_quoted_text_claims(prompt, value)
        claims = validate_claims(prompt, expanded)
        self.assertEqual([claim["type"] for claim in claims], ["text", "text"])
        self.assertEqual(len(repairs), 2)

        with self.assertRaisesRegex(ValueError, "requires a separate count claim"):
            validate_claims(
                "many trees",
                {"claims": [{"id": "c01", "source_text": "many trees", "claim": "Trees are present.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""}]},
            )

    def test_normalizes_viewpoint_and_removes_exact_duplicate(self):
        prompt = "top view photography of a river"
        value = {"claims": [
            {"id": "c01", "source_text": "top view photography", "claim": "The image is captured from a top view.", "answer": "Yes", "type": "viewpoint", "visually_verifiable": True, "invalid_reason": ""},
            {"id": "c02", "source_text": "a river", "claim": "A river is present.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
            {"id": "c03", "source_text": "a river", "claim": "A river is present!", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
        ]}
        expanded, repairs = expand_quoted_text_claims(prompt, value)
        claims = validate_claims(prompt, expanded)
        self.assertEqual([claim["type"] for claim in claims], ["style", "object"])
        self.assertIn("normalized type viewpoint to style", repairs)
        self.assertTrue(any(item.startswith("removed exact duplicate") for item in repairs))

    def test_quoted_text_presence_can_be_attribute_typed(self):
        prompt = "a blackboard with text 'GO' on it"
        value = {"claims": [
            {"id": "c01", "source_text": "with text 'GO' on it", "claim": "The blackboard has text on it.", "answer": "Yes", "type": "attribute", "visually_verifiable": True, "invalid_reason": ""},
            {"id": "c02", "source_text": "'GO'", "claim": "The visible text reads 'GO'.", "answer": "Yes", "type": "text", "visually_verifiable": True, "invalid_reason": ""},
        ]}
        expanded, repairs = expand_quoted_text_claims(prompt, value)
        self.assertEqual(repairs, [])
        self.assertEqual(len(validate_claims(prompt, expanded)), 2)

    def test_font_attribute_does_not_count_as_text_presence(self):
        prompt = "a board with text 'GO', serif font"
        value = {"claims": [
            {"id": "c01", "source_text": "text 'GO'", "claim": "The text 'GO' is present.", "answer": "Yes", "type": "text", "visually_verifiable": True, "invalid_reason": ""},
            {"id": "c02", "source_text": "serif font", "claim": "The text uses a serif font.", "answer": "Yes", "type": "attribute", "visually_verifiable": True, "invalid_reason": ""},
        ]}
        expanded, repairs = expand_quoted_text_claims(prompt, value)
        self.assertIn("added text-presence claim for 'GO'", repairs)
        self.assertEqual(len(validate_claims(prompt, expanded)), 3)

    def test_adds_presence_for_unquoted_exact_text_interpretation(self):
        prompt = "i am the alpha and the omega"
        value = {"claims": [
            {"id": "c01", "source_text": prompt, "claim": "The text 'i am the alpha and the omega' is present.", "answer": "Yes", "type": "text", "visually_verifiable": True, "invalid_reason": ""},
        ]}
        expanded, repairs = expand_quoted_text_claims(prompt, value)
        self.assertEqual(repairs, ["added generic text-presence claim for unquoted exact text"])
        self.assertEqual(len(validate_claims(prompt, expanded)), 2)

    def test_plurality_must_not_be_duplicated_in_object_presence(self):
        prompt = "many trees"
        with self.assertRaisesRegex(ValueError, "must not be repeated"):
            validate_claims(
                prompt,
                {"claims": [
                    {"id": "c01", "source_text": "many trees", "claim": "Many trees are present.", "answer": "Yes", "type": "object", "visually_verifiable": True, "invalid_reason": ""},
                    {"id": "c02", "source_text": "many trees", "claim": "There are many trees.", "answer": "Yes", "type": "count", "visually_verifiable": True, "invalid_reason": ""},
                ]},
            )


if __name__ == "__main__":
    unittest.main()
