import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from diagnose_genai_reference_spread import diagnose, frozen_selection_counts


class ReferenceSpreadTests(unittest.TestCase):
    def test_original_full_pool_lists_retained(self):
        methods = ('D', 'L', 'E', 'combined_atomic', 'combined_extra')
        signals = [dict(sample_id=f'{i:02d}', Q=0, **{m:20-i for m in methods}) for i in range(20)]
        labels = [dict(sample_id=r['sample_id'], rater_min=5, rater_max=5) for r in signals]
        selections = {str(f):{m:[r['sample_id'] for r in signals[:int(20*f+.5)]] for m in methods}
                      for f in (.05, .1, .2)}
        result = frozen_selection_counts(signals, labels, selections)
        self.assertEqual(result['0.1']['methods']['L']['captured_strict_reference_events'], 2)
        selections['0.1']['L'] = ['18', '19']
        with self.assertRaises(ValueError):
            frozen_selection_counts(signals, labels, selections)

    def test_mean_error_can_lack_unanimous_large_gap(self):
        labels = [dict(sample_id='x', rater_count=3, rater_min=2, rater_max=4, human_score_01=.5)]
        c, _ = diagnose([dict(sample_id='x', Q=.1)], labels)
        self.assertEqual(c['primary_mean_errors'], 1)
        self.assertEqual(c['all_raters_same_direction_large'], 0)

    def test_strict_threshold_boundary(self):
        labels = [dict(sample_id='x', rater_count=3, rater_min=4, rater_max=4, human_score_01=.75)]
        c, _ = diagnose([dict(sample_id='x', Q=.5)], labels)
        self.assertEqual(c['primary_mean_errors'], 0)
        c, _ = diagnose([dict(sample_id='x', Q=.49)], labels)
        self.assertEqual(c['robust_under_scores'], 1)
