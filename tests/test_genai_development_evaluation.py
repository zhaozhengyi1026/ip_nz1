import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from evaluate_genai_development_pilot import evaluate_pool


class DevelopmentEvaluationTest(unittest.TestCase):
    def setUp(self):
        self.features = {f'{index:03d}': dict(prompt_group=str(index//2), audited_score=.9,
                                             judge_1_score=.9, judge_2_score=.9, D=0, L=0, E=0,
                                             combined_atomic=0, combined_extra=0) for index in range(20)}
        self.labels = {key: dict(human_score_01=.1) for key in self.features}
        self.selections = {str(fraction): {name: sorted(self.features)[:int(20*fraction+.5)]
                                          for name in ('D', 'L', 'E', 'combined_atomic', 'combined_extra')}
                           for fraction in (.05, .1, .2)}

    def test_identical_methods_have_zero_paired_differences(self):
        cells = evaluate_pool(self.features, self.labels, self.selections)
        self.assertEqual(len(cells), 3)
        for cell in cells:
            for contrast in cell['contrasts'].values():
                for metric in ('error_recall', 'captured_error_mass_fraction'):
                    self.assertEqual(contrast['metrics'][metric]['difference_a_minus_b'], 0)
                    self.assertEqual(contrast['metrics'][metric]['ci95_low'], 0)
                    self.assertEqual(contrast['metrics'][metric]['ci95_high'], 0)

    def test_changed_ranking_rejected(self):
        self.selections['0.1']['D'] = ['018', '019']
        with self.assertRaises(ValueError):
            evaluate_pool(self.features, self.labels, self.selections)
