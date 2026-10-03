import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('structure_checker', ROOT/'scripts/check_manuscript_structure_numbers.py')
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class StructureNumbersTest(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
        self.inputs = CHECKER.load_inputs()

    def test_real_aggregates(self):
        self.assertEqual(CHECKER.check(self.text, *self.inputs), 21)

    def test_agreement_percentage_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('78.3% of all images', '78.4% of all images'), *self.inputs)

    def test_oracle_ratio_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('47.7% and 54.0%', '47.8% and 54.0%'), *self.inputs)

    def test_slice_rate_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('30.14/37.09/29.60/22.36%', '30.15/37.09/29.60/22.36%'), *self.inputs)

    def test_subpool_rows_are_not_counted_twice(self):
        self.inputs[1] = [r for r in self.inputs[1] if r['pool']=='all'] + [r for r in self.inputs[1] if r['pool']=='seen_generators']*2
        self.assertEqual(CHECKER.check(self.text, *self.inputs), 21)


if __name__ == '__main__':
    unittest.main()
