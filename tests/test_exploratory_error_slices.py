import unittest
from scripts.summarize_exploratory_error_slices import question_bin, spread_bin, summarize


class ErrorSliceTests(unittest.TestCase):
    def test_question_boundaries(self):
        self.assertEqual([question_bin(v) for v in (0, 1, 3, 4, 6, 7)], ['0', '1-3', '1-3', '4-6', '4-6', '7+'])

    def test_spread_boundaries(self):
        self.assertEqual([spread_bin(v) for v in (0, .125, .25, .251)], ['0', '(0,0.125]', '(0.125,0.25]', '>0.25'])

    def test_empty_denominators_are_null(self):
        result = summarize([])
        self.assertEqual(result['images'], 0)
        self.assertIsNone(result['error_rate'])
        self.assertIsNone(result['common_error_rate_agreement'])

    def test_common_rate_uses_agreement_denominator(self):
        rows = [dict(prompt_group='p', error=.5, event=True, agreement=True, common=True),
                dict(prompt_group='p', error=.2, event=False, agreement=False, common=False)]
        result = summarize(rows)
        self.assertEqual(result['common_error_rate_all'], .5)
        self.assertEqual(result['common_error_rate_agreement'], 1.)
        self.assertEqual(result['prompt_clusters'], 1)
