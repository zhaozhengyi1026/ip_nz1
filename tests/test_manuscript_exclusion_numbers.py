import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('exclusion_checker', ROOT/'scripts/check_manuscript_exclusion_numbers.py')
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class ExclusionNumbersTest(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
        self.inputs = CHECKER.load_inputs()

    def test_real_aggregates(self):
        self.assertEqual(CHECKER.check(self.text, *self.inputs), 7)

    def test_recall_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('15.44/15.52%', '15.45/15.52%'), *self.inputs)

    def test_random_seed_duplicate(self):
        rows = [r for r in self.inputs[1] if r['method']=='random']
        rows[1]['seed'] = rows[0]['seed']
        with self.assertRaises(ValueError):
            CHECKER.check(self.text, *self.inputs)

    def test_ordering_contradiction(self):
        next(r for r in self.inputs[1] if r['method']=='combined')['error_recall'] = '1'
        with self.assertRaises(ValueError):
            CHECKER.check(self.text, *self.inputs)

    def test_duplicated_contrast(self):
        self.inputs[2]['comparisons'][1] = self.inputs[2]['comparisons'][0]
        with self.assertRaises(ValueError):
            CHECKER.check(self.text, *self.inputs)


if __name__ == '__main__':
    unittest.main()
