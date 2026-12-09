from itertools import product
import math
import unittest

import numpy as np

from scripts import analyze_geneval_budget_feasibility as a
from scripts import analyze_geneval_score_correction as c


class FeasibilityTests(unittest.TestCase):
    def test_uniform_inverse_matches_every_budget(self):
        for n in [4, 24, 64]:
            for variance in [0., .02, .2]:
                for eps in a.GOALS:
                    expected = next(b for b in range(2, n + 1) if variance * (1 / b - 1 / n) <= eps ** 2 + a.TOL)
                    self.assertEqual(a.uniform_inverse_budget(variance, n, eps), expected)

    def test_first_and_stable_are_distinct_for_nonmonotone_profile(self):
        result = a.first_and_stable([(2, .01), (3, .2), (4, .005)], .05)
        self.assertEqual(result, {'first': 2, 'stable': 4})

    def test_label_free_range_bound_covers_all_binary_labels(self):
        q = np.array([.01, .2, .8, .99])
        for target, r in [([], 2), ([0], 2)]:
            bound = a.label_free_bounds(q, target, r, len(target) + r)
            for y in product([0., 1.], repeat=4):
                actual = c.exact_variance(q, np.array(y), target, r)
                self.assertLessEqual(actual, bound['mse_upper'] + 1e-14)

    def test_census_and_logical_width_are_not_oracle_variance(self):
        q = np.array([.2, .3, .9, .8])
        self.assertEqual(a.label_free_bounds(q, [], 4, 4)['ci_halfwidth_upper'], 0.)
        self.assertEqual(a.label_free_bounds(q, [], 3, 3)['logical_halfwidth'], 1 / 8)
        for n, expected in [(24, [24, 22]), (64, [62, 58])]:
            actual = [next(b for b in range(2, n + 1) if (n - b) / (2 * n) <= eps + a.TOL) for eps in a.GOALS]
            self.assertEqual(actual, expected)

    def test_zero_oracle_variance_does_not_shrink_label_free_certificate(self):
        n = 24
        q, y = np.zeros(n), np.ones(n)
        self.assertEqual(c.exact_variance(q, y, [], 2), 0.)
        bound = a.label_free_bounds(q, [], 2, 2)
        self.assertGreater(bound['mse_upper'], .05 ** 2)
        self.assertGreater(bound['ci_halfwidth_upper'], .05)


if __name__ == '__main__':
    unittest.main()
