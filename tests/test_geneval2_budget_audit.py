import unittest

from scripts import analyze_geneval2_budget_audit as a


def feature(sid, p, g, hard=0, prompt=None):
    return {'sample_id': sid, 'prompt_id': prompt or sid, 'source': 'sdxl',
            'scores': {j: {'vqa': p, 'gm': g, 'hard': hard} for j in a.JUDGES}}


class BudgetAuditTests(unittest.TestCase):
    def test_feature_label_leakage_is_rejected(self):
        r = feature('a', .1, .2)
        a.validate_features([r])
        r['human'] = 1
        with self.assertRaises(ValueError):
            a.validate_features([r])

    def test_midrank_ties_and_monotone_invariance(self):
        self.assertEqual(a.midranks([1, 1, 2]), [.25, .25, 1.])
        self.assertEqual(a.midranks([2]), [.5])
        x = [.02, .2, .2, .9]
        self.assertEqual(a.midranks(x), a.midranks([v * v for v in x]))

    def test_budgets_and_reselection_when_top_image_is_absent(self):
        self.assertEqual([a.budget(128, f) for f in a.FRACTIONS], [7, 13, 26])
        self.assertEqual([a.budget(113, f) for f in a.FRACTIONS], [6, 12, 23])
        rows = [feature('a', .1, .1), feature('b', .4, .4), feature('c', .9, .9)]
        self.assertEqual(a.selected_indices(rows, a.JUDGES[0], .1)['low_gm'], [0])
        sample = rows[1:]
        # The original selected ID a is absent, so a fixed-list bootstrap would
        # select nothing; the declared procedure reselects b instead.
        chosen = a.selected_indices(sample, a.JUDGES[0], .1)['low_gm']
        self.assertEqual([sample[i]['sample_id'] for i in chosen], ['b'])

    def test_zero_error_denominators_remain_undefined(self):
        result = a.metric([0, 0], [0, 0], [0])
        self.assertIsNone(result['recall'])
        self.assertIsNone(result['shared_recall'])
        self.assertEqual(result['precision'], 0)

    def test_exact_random_distribution(self):
        result = a.hypergeom(4, 2, 2)
        self.assertEqual(result['distribution'], [[0, 1 / 6], [1, 4 / 6], [2, 1 / 6]])
        self.assertEqual(result['expected_captured'], 1)
        self.assertEqual(result['captured_prediction_interval_95'], [0, 2])
        self.assertIsNone(a.hypergeom(4, 0, 2)['recall'])

    def test_frozen_probability_rounding_is_preserved_not_clipped(self):
        r = feature('a', 1 + 8e-9, .9)
        a.validate_features([r])
        self.assertEqual(a.priorities([r], a.JUDGES[0])['raw_gap'], [abs(1 + 8e-9 - .9)])
        r['scores'][a.JUDGES[0]]['vqa'] = 1.0001
        with self.assertRaises(ValueError):
            a.validate_features([r])

    def test_bootstrap_duplicates_and_missing_error_replicates(self):
        rows = [feature('a', .9, .1, hard=1), feature('b', .2, .2)]
        humans = {'a': 0, 'b': 0}
        result = a.bootstrap(rows, humans, resamples=40, min_valid=1)
        again = a.bootstrap(rows, humans, resamples=40, min_valid=1)
        self.assertEqual(result, again)
        key = a.JUDGES[0] + '/0.1/method/raw_gap/recall'
        self.assertGreater(result['valid'][key], 0)
        self.assertLess(result['valid'][key], 40)
        self.assertEqual(result['valid'][a.JUDGES[0] + '/0.1/method/raw_gap/precision'], 40)
        copied = [rows[0], rows[0]]
        self.assertEqual(a.rankings(copied, a.JUDGES[0])['raw_gap'], [0, 1])


if __name__ == '__main__':
    unittest.main()
