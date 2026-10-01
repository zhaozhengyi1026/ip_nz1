import unittest
from scripts.exploratory_prompt_templates import ATOMIC_ORIGINAL, ATOMIC_VERIFICATION, HOLISTIC_VERIFICATION


class PromptTemplateTests(unittest.TestCase):
    def test_original_unchanged_and_verification_keeps_question(self):
        self.assertEqual(ATOMIC_ORIGINAL, 'Answer the following question about the image. Answer Yes or No. {question}')
        self.assertEqual(ATOMIC_VERIFICATION.count('{question}'), 1)
        self.assertIn('Is the cat red?', ATOMIC_VERIFICATION.format(question='Is the cat red?'))

    def test_holistic_preserves_complete_prompt(self):
        self.assertEqual(HOLISTIC_VERIFICATION.count('{prompt}'), 1)
        self.assertIn('Two blue birds', HOLISTIC_VERIFICATION.format(prompt='Two blue birds'))
        self.assertIn('exactly one word', HOLISTIC_VERIFICATION)
