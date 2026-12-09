from itertools import combinations
import unittest

import numpy as np

from scripts import analyze_geneval_score_correction as a


def fixture():
    features = {'old_geneval': {}, 'geneval2': {}}
    for dataset in features:
        sources = ['sdv2_historical', 'if_xl_historical', 'sdxl', 'qwen_image'] if dataset == 'old_geneval' else ['sdxl', 'qwen_image']
        for source in sources:
            rows = []
            for i in range(24 if dataset == 'old_geneval' else 64):
                machine = {'official': {'hard': i % 2}} if dataset == 'old_geneval' else {j: {'vqa': (i + 1) / 65, 'gm': (64 - i) / 65, 'hard': i % 2} for j in ['earlier', 'recent']}
                q = {'official': float(i % 2)} if dataset == 'old_geneval' else {j + '_' + m: machine[j][m] for j in machine for m in ['vqa', 'gm']}
                rows.append({'sample_id': dataset + source + str(i), 'prompt_id': str(i), 'q': q, 'machine': machine})
            features[dataset][source] = rows
    return features


class ScoreCorrectionTests(unittest.TestCase):
    def test_exact_unbiasedness_and_variance_by_complete_enumeration(self):
        q = np.array([0., .8, .2, 1.])
        y = np.array([0., 1., 1., 1.])
        target = [1]
        sample = np.array(list(combinations([0, 2, 3], 2)))
        result = a.residual_estimates(q, y, target, sample)
        self.assertAlmostEqual(result.mean(), y.mean(), places=15)
        self.assertAlmostEqual(result.var(), a.exact_variance(q, y, target, 2), places=15)

    def test_small_budgets_keep_two_random_labels_and_no_clipping(self):
        self.assertEqual([a.budget(24, f) for f in a.FRACTIONS], [2, 3, 5])
        self.assertEqual([a.budget(64, f) for f in a.FRACTIONS], [4, 7, 13])
        self.assertEqual(a.allocation(24, 2, True), (0, 2))
        self.assertEqual(a.allocation(24, 3, True), (1, 2))
        self.assertEqual(a.allocation(64, 7, True), (3, 4))
        point = a.residual_estimates(np.array([0., 0., 1., 1.]), np.ones(4), [], np.array([[0, 1]]))
        self.assertEqual(point[0], 1.5)

    def test_census_is_exact(self):
        q, y = np.array([.9, .01, .6]), np.array([0., 1., 1.])
        estimate = a.residual_estimates(q, y, [1], np.array([[0, 2], [2, 0]]))
        np.testing.assert_array_equal(estimate, [2 / 3, 2 / 3])
        self.assertEqual(a.exact_variance(q, y, [1], 2), 0)

    def test_zero_width_and_empty_intervals_are_not_false_coverage(self):
        interval = a.interval_stats(np.array([0.]), 0., np.array([0.]), np.array([.5]), .25)
        self.assertEqual(interval['coverage'], 0)
        empty = a.interval_stats(np.array([2.]), 0., np.array([0.]), np.array([1.]), .5)
        self.assertEqual(empty['empty_fraction'], 1)
        self.assertEqual(empty['coverage'], 0)

    def test_label_free_draws_keep_costs_and_shared_randomization(self):
        features = fixture()
        designs, draws = a.make_designs(features, replays=20)
        for d in designs:
            if d['random_count']:
                sample = draws[d['draw_key']]
                self.assertTrue(all(len(set(row)) == d['random_count'] for row in sample))
                self.assertFalse(any(set(row) & set(d['target']) for row in sample))
                self.assertEqual(d['labels_used'], d['nominal_budget'])
        uniform = [d for d in designs if d['dataset'] == 'geneval2' and d['source'] == 'sdxl' and d['fraction'] == .1 and d['method'] in a.RANDOM_METHODS]
        self.assertEqual(len({d['draw_key'] for d in uniform}), 1)
        features['geneval2']['sdxl'][0]['human'] = 1
        with self.assertRaises(ValueError):
            a.make_designs(features, replays=2)

    def test_ranking_ties_are_not_counted_as_correct(self):
        designs = [{'dataset': 'geneval2', 'variant': 'recent_gm', 'fraction': .1, 'method': 'x', 'source': source, 'id': source} for source in ['a', 'b']]
        results = {'a': {'truth': .2}, 'b': {'truth': .8}}
        arrays = {'a': np.array([.1, .5, .9]), 'b': np.array([.9, .5, .1])}
        result = a.ranking_summary(designs, results, arrays)[0]
        self.assertAlmostEqual(result['mean_pair_reversal_fraction'], 1 / 3)
        self.assertAlmostEqual(result['mean_pair_tie_fraction'], 1 / 3)
        self.assertAlmostEqual(result['all_pairs_strictly_correct_fraction'], 1 / 3)


if __name__ == '__main__':
    unittest.main()
