import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from analyze_fresh_uncertain_sensitivity import enumerate_bounds


class SensitivityTests(unittest.TestCase):
    def test_equal_predictions_preserve_difference(self):
        r = enumerate_bounds([dict(conditions=4, known_mismatches=[0, 1],
                                   unknown_predictions=[(True, True)])])
        self.assertEqual(r['scenarios'], 2)
        self.assertEqual(r['difference_range'], [-.25, -.25])

    def test_opposing_predictions_change_difference(self):
        r = enumerate_bounds([dict(conditions=1, known_mismatches=[0, 0],
                                   unknown_predictions=[(True, False)])])
        self.assertEqual(r['difference_range'], [-1, 1])

    def test_image_weight_not_condition_weight(self):
        r = enumerate_bounds([dict(conditions=2, known_mismatches=[1, 0], unknown_predictions=[]),
                              dict(conditions=8, known_mismatches=[0, 0], unknown_predictions=[])])
        self.assertEqual(r['qwen_range'], [.25, .25])


if __name__ == '__main__':
    unittest.main()
