import unittest
from scripts.verify_exploratory_selection_freeze import independently_derived


class IndependentDerivationTests(unittest.TestCase):
    def test_compute_uses_original_not_backend_calibration(self):
        original = {'judge_1_score': '.8', 'judge_2_score': '.6',
                    'atomic_score': '.1', 'atomic_question_count': '3'}
        channels = {'qwen_holistic': {'calibrated_score': '.9'},
                    'gemma_holistic': {'calibrated_score': '.2'},
                    'qwen_atomic': {'calibrated_score': '.5', 'available': 'True'},
                    'gemma_atomic': {'calibrated_score': '', 'available': 'False'}}
        values = independently_derived(original, channels)
        self.assertAlmostEqual(values['call_budget_atomic'], .6)
        self.assertAlmostEqual(values['qwen_backend_discrepancy'], .2)
        self.assertAlmostEqual(values['call_budget_holistic'], .7)

    def test_one_question_falls_back_compute_only(self):
        original = {'judge_1_score': '.8', 'judge_2_score': '.6',
                    'atomic_score': '.1', 'atomic_question_count': '1'}
        channels = {'qwen_holistic': {'calibrated_score': '.9'},
                    'gemma_holistic': {'calibrated_score': '.2'},
                    'qwen_atomic': {'calibrated_score': '.5', 'available': 'True'},
                    'gemma_atomic': {'calibrated_score': '.1', 'available': 'True'}}
        values = independently_derived(original, channels)
        self.assertAlmostEqual(values['call_budget_atomic'], .2)
        self.assertAlmostEqual(values['gemma_backend_discrepancy'], .6)
