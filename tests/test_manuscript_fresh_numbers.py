import copy
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from check_manuscript_fresh_numbers import check


class FreshProseTests(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
        load = lambda p: json.loads((ROOT/'research/artifacts'/p).read_text(encoding='utf-8'))
        self.aggregate = load('fresh_human_panel_aggregate_v2_2026-10-05.json')
        self.sensitivity = load('fresh_uncertain_sensitivity_2026-10-05.json')

    def test_current_associations(self):
        self.assertEqual(check(self.text, self.aggregate, self.sensitivity), 8)

    def test_wrong_interval_rejected(self):
        with self.assertRaises(ValueError):
            check(self.text.replace('[-2.68, 1.25]', '[-2.68, 9.25]'), self.aggregate, self.sensitivity)

    def test_changed_unknown_predictions_rejected(self):
        changed = copy.deepcopy(self.sensitivity)
        changed['unknown_predictions_both_yes'] = 4
        with self.assertRaises(ValueError):
            check(self.text, self.aggregate, changed)
