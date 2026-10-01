import unittest
from scripts.summarize_exploratory_compute_cost import cost


class ComputeCostTests(unittest.TestCase):
    def test_per_question_cost_sums_and_empty_has_zero_calls(self):
        row = {'questions': [{'inference_seconds': 1.25, 'input_token_count': 4},
                             {'inference_seconds': 2.5, 'input_token_count': 7}]}
        self.assertEqual(cost(row, True), {'calls': 2, 'seconds': 3.75, 'input_tokens': 11})
        self.assertEqual(cost({'questions': []}, True)['calls'], 0)

    def test_invalid_measured_cost_rejected(self):
        for row in ({'inference_seconds': float('nan'), 'input_token_count': 1},
                    {'inference_seconds': -1, 'input_token_count': 1},
                    {'inference_seconds': 1, 'input_token_count': 1.5}):
            with self.assertRaises(ValueError):
                cost(row)
