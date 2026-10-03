import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('resource_checker', ROOT/'scripts/check_manuscript_resource_numbers.py')
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class ResourceNumbersTest(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
        self.inputs = CHECKER.load_inputs()

    def test_real_aggregates(self):
        self.assertEqual(CHECKER.check(self.text, *self.inputs), 12)

    def test_old_rounding_error_rejected(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('+0.41pp for both maps', '+0.40pp for both maps'), *self.inputs)

    def test_resource_ratio_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('a ratio of 1.117', 'a ratio of 1.118'), *self.inputs)

    def test_interval_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('[-0.25,4.68]', '[-0.24,4.68]'), *self.inputs)


if __name__ == '__main__':
    unittest.main()
