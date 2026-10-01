import unittest
from scripts.bootstrap_exploratory_sensitivity import paired
from scripts.bootstrap_audit_difference import bootstrap_differences


class SufficientBootstrapTests(unittest.TestCase):
    def test_exact_reference_cluster_draws_and_intervals(self):
        features = {str(i): {'prompt_group': str(i // 2), 'audited_score': str(.1 * i)} for i in range(8)}
        labels = {str(i): {'human_score_01': str(.7 - .03 * i)} for i in range(8)}
        a, b = {'0', '2', '7'}, {'1', '3', '6'}
        fast = paired(features, labels, a, b, 41, 6910)
        reference = bootstrap_differences(features, labels, a, b, .25, 41, 6910)
        for metric in reference['metrics']:
            for key, value in reference['metrics'][metric].items():
                if value is None:
                    self.assertIsNone(fast['metrics'][metric][key])
                else:
                    self.assertAlmostEqual(fast['metrics'][metric][key], value, places=12)
