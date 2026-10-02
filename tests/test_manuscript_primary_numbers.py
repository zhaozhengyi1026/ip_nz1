import csv
import json
from pathlib import Path
import unittest
from scripts.check_manuscript_primary_numbers import check, check_holdout_costs

ROOT = Path(__file__).resolve().parents[1]


class PrimaryNumbersTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = (ROOT / 'research/manuscript_v0.md').read_text(encoding='utf-8')
        with (ROOT / 'research/artifacts/evalmuse_test_2600_selection_results.csv').open(encoding='utf-8', newline='') as handle:
            cls.rows = list(csv.DictReader(handle))
        cls.bootstrap = json.loads((ROOT / 'research/artifacts/evalmuse_test_2600_frozen_comparison_bootstrap.json').read_text(encoding='utf-8'))
        cls.costs = json.loads((ROOT / 'research/artifacts/evalmuse_test_2600_inference_costs.json').read_text(encoding='utf-8'))

    def test_current_holdout_costs(self):
        self.assertEqual(check_holdout_costs(self.text, self.rows, self.bootstrap, self.costs), 31)

    def test_detects_wrong_holdout_metric(self):
        changed = self.text.replace('0.1603/0.6333/0.1415', '0.9999/0.6333/0.1415')
        self.assertNotEqual(changed, self.text)
        with self.assertRaisesRegex(ValueError, 'holdout metric mismatch'):
            check_holdout_costs(changed, self.rows, self.bootstrap, self.costs)

    def test_detects_wrong_visual_cost(self):
        changed = self.text.replace('921.11 measured inference', '999.99 measured inference')
        self.assertNotEqual(changed, self.text)
        with self.assertRaisesRegex(ValueError, 'cost mismatch'):
            check_holdout_costs(changed, self.rows, self.bootstrap, self.costs)

    def test_current_numbers(self):
        self.assertEqual(check(self.text, self.rows, self.bootstrap), 27)

    def test_detects_wrong_table_value(self):
        changed = self.text.replace('| Combined | 0.1320 |', '| Combined | 0.9999 |')
        self.assertNotEqual(changed, self.text)
        with self.assertRaisesRegex(ValueError, 'primary table mismatch'):
            check(changed, self.rows, self.bootstrap)

    def test_detects_wrong_interval(self):
        changed = self.text.replace('[-0.0454, 0.0013]', '[-0.0454, 0.9999]')
        self.assertNotEqual(changed, self.text)
        with self.assertRaisesRegex(ValueError, 'primary contrast mismatch'):
            check(changed, self.rows, self.bootstrap)
