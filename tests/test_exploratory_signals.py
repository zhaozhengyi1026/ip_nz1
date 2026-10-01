import unittest
from scripts.exploratory_signals import acquisition_signals


class ExploratorySignalTests(unittest.TestCase):
    def test_audited_target_stays_original_pair(self):
        result = acquisition_signals(.8, .6, .1, .9, .2, .4, 3)
        self.assertAlmostEqual(result["audited_score"], .7)
        self.assertAlmostEqual(result["call_budget_holistic"], .8)
        self.assertAlmostEqual(result["call_budget_atomic"], .5)

    def test_insufficient_calls_share_fallback(self):
        result = acquisition_signals(.8, .6, .1, .9, .2, .4, 1)
        self.assertAlmostEqual(result["call_budget_atomic"], .2)
        self.assertAlmostEqual(result["call_budget_holistic"], .2)

    def test_backend_union_does_not_change_compute_comparison(self):
        result = acquisition_signals(.8, .6, .1, .9, .2, None, 3, True)
        self.assertAlmostEqual(result["gemma_backend_discrepancy"], .2)
        self.assertAlmostEqual(result["qwen_backend_discrepancy"], .2)
        self.assertAlmostEqual(result["call_budget_atomic"], .5)

    def test_missing_atomic_uses_fallback(self):
        result = acquisition_signals(.8, .6, .1, .9, None, None, 0, True)
        self.assertAlmostEqual(result["call_budget_atomic"], .2)
