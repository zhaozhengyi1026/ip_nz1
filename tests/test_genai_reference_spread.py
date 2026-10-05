import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from diagnose_genai_reference_spread import diagnose


class ReferenceSpreadTests(unittest.TestCase):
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
