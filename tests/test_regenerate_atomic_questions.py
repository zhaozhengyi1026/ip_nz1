import json
import unittest
from scripts.regenerate_atomic_questions import claim_input, QUESTION_PROMPT


class RegenerateQuestionTests(unittest.TestCase):
    def test_only_valid_frozen_claims_enter_generation(self):
        claim = dict(id='c01', source_text='red fox', claim='The fox is red.',
                     answer='Yes', type='attribute', visually_verifiable=True)
        invalid = dict(claim, id='c02', visually_verifiable=False)
        value = json.loads(claim_input(dict(claims=[claim, invalid], human_score=0)))
        self.assertEqual(len(value), 1)
        self.assertEqual(value[0]['claim'], claim['claim'])
        self.assertNotIn('human_score', str(value))

    def test_duplicate_claims_rejected(self):
        with self.assertRaises(ValueError):
            claim_input(dict(claims=[{'id': 'c01'}, {'id': 'c01'}]))

    def test_prompt_preserves_answers(self):
        self.assertIn('positive proposition', QUESTION_PROMPT)
        self.assertIn('exactly one question per claim', QUESTION_PROMPT)
