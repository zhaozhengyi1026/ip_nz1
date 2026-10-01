import unittest
from scripts.exploratory_backend_sensitivity import backend_scores


class BackendSensitivityTests(unittest.TestCase):
    original = {'audited_score': '.7', 'judge_1_score': '.8', 'judge_2_score': '.6'}
    mapping = {'method': 'isotonic', 'x_thresholds': [0, 1], 'y_thresholds': [.1, .9]}

    def row(self, raw, mass=1., text='Yes'):
        return {'atomic_mean_raw': raw, 'questions': [
            {'yes_no_total_probability_mass': mass, 'generated_text': text}]}

    def score(self, left, right, threshold=.5, calibration='identity'):
        return backend_scores(self.original, left, right, self.mapping,
                              self.mapping, threshold, calibration)

    def test_identity_keeps_raw_and_original_target(self):
        q, g, available = self.score(self.row(.2), self.row(.4))
        self.assertTrue(available)
        self.assertAlmostEqual(q, .5)
        self.assertAlmostEqual(g, .3)

    def test_isotonic_uses_fixed_maps(self):
        q, g, available = self.score(self.row(.2), self.row(.4), calibration='isotonic')
        self.assertTrue(available)
        self.assertAlmostEqual(q, .44)
        self.assertAlmostEqual(g, .28)

    def test_one_abstention_falls_back_both_routes(self):
        q, g, available = self.score(self.row(.2), self.row(.4, text='Cannot answer'))
        self.assertFalse(available)
        self.assertAlmostEqual(q, .2)
        self.assertAlmostEqual(g, .2)

    def test_threshold_changes_eligibility_not_target(self):
        self.assertTrue(self.score(self.row(.2), self.row(.4, mass=.6))[2])
        self.assertFalse(self.score(self.row(.2), self.row(.4, mass=.6), threshold=.9)[2])

    def test_missing_aggregate_and_unknown_calibration_rejected(self):
        with self.assertRaises(ValueError):
            self.score(self.row(None), self.row(.4))
        with self.assertRaises(ValueError):
            self.score(self.row(.2), self.row(.4), calibration='tuned')
