import unittest
from scripts.resource_template_signals import signals


class ResourceTemplateSignalTests(unittest.TestCase):
    scores = (.8, .6, .9, .2, .99, .01)

    def test_target_and_unrestricted_ranges(self):
        result = signals(self.scores, .1, .5, .3, 4)
        self.assertAlmostEqual(result['audited_score'], .7)
        self.assertAlmostEqual(result['four_score_range_unrestricted'], .7)
        self.assertAlmostEqual(result['six_score_range_unrestricted'], .98)
        self.assertAlmostEqual(result['atomic_4_call_control'], .6)
        self.assertAlmostEqual(result['original_wrapper_discrepancy'], .2)

    def test_three_questions_only_two_call_control_eligible(self):
        result = signals(self.scores, .1, .5, .3, 3)
        self.assertAlmostEqual(result['holistic_2_call_control'], .7)
        self.assertAlmostEqual(result['holistic_4_call_control'], .2)
        self.assertAlmostEqual(result['atomic_4_call_control'], .2)

    def test_wrapper_abstention_does_not_suppress_compute(self):
        result = signals(self.scores, .1, .5, None, 4)
        self.assertAlmostEqual(result['atomic_4_call_control'], .6)
        self.assertAlmostEqual(result['verification_wrapper_discrepancy'], .2)
        self.assertAlmostEqual(result['original_wrapper_discrepancy'], .2)

    def test_missing_original_atomic_keeps_unrestricted_signal(self):
        result = signals(self.scores, None, None, .3, 4)
        self.assertAlmostEqual(result['holistic_2_call_control'], .2)
        self.assertAlmostEqual(result['six_score_range_unrestricted'], .98)

    def test_invalid_values_rejected(self):
        for scores, atomic, count in ((self.scores[:4], .1, 4),
                                       (self.scores, float('nan'), 4),
                                       (self.scores, .1, -1), (self.scores, .1, True)):
            with self.assertRaises(ValueError):
                signals(scores, atomic, .5, .3, count)
