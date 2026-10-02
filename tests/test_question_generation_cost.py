import unittest
from scripts.summarize_question_generation_cost import generation_cost


class QuestionGenerationCostTests(unittest.TestCase):
    def test_failed_attempt_is_charged_but_inherited_cost_is_not(self):
        artifact = dict(generation_attempts=[dict(prompt_group='p', valid=False, inference_seconds=3.,
                        input_token_count=10, generated_token_count=4)], inherited_failure_groups=5,
                        load_seconds=2., inference_peak_memory_bytes=100,
                        records=[dict(claim_generation={'inference_seconds': 999})])
        result = generation_cost(artifact)
        self.assertEqual(result['inference_seconds'], 3.)
        self.assertEqual(result['new_validation_failures'], 1)
        self.assertEqual(result['inherited_failed_groups'], 5)
