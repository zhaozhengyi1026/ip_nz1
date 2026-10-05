"""Saved-public-aggregate checks, not independently recomputed statistics."""
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from check_manuscript_genai_numbers import check, check_transport


class GenaiProseTest(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
        names = ('genai_development_pilot_results_2026-10-05.json',
                 'genai_cost_pilot_measurements_2026-10-05.json',
                 'genai_selector_definition_diagnostic_2026-10-05.json')
        self.inputs = [json.loads((ROOT/'research/artifacts'/name).read_text(encoding='utf-8')) for name in names]

    def test_current_associations(self):
        self.assertEqual(check(self.text, *self.inputs), 11)

    def test_swapped_method_counts_are_rejected(self):
        altered = self.text.replace('global raw disagreement found 17 errors',
                                    'global raw disagreement found 4 errors')
        with self.assertRaises(ValueError): check(altered, *self.inputs)

    def test_wrong_cost_ratio_is_rejected(self):
        altered = self.text.replace('a 6.733 ratio', 'a 0.733 ratio')
        with self.assertRaises(ValueError): check(altered, *self.inputs)

    def test_transport_associations(self):
        diagnostic = json.loads((ROOT/'research/artifacts/genai_score_transport_diagnostic_2026-10-05.json').read_text(encoding='utf-8'))
        self.assertEqual(check_transport(self.text, diagnostic), 6)
        with self.assertRaises(ValueError):
            check_transport(self.text.replace('signed bias -.1195', 'signed bias .1195'), diagnostic)
        with self.assertRaises(ValueError):
            check_transport(self.text.replace('gave -.0740 for atomic', 'gave .0740 for atomic'), diagnostic)


if __name__ == '__main__': unittest.main()
