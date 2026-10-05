import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from prepare_genai_cost_pilot import select_rows


class CostScopeTest(unittest.TestCase):
    def setUp(self):
        self.split = {'development_components': [[f'{i:05d}'] for i in range(64)]}
        self.models = list('abcdef')
        self.rows = [dict(prompt_group=f'{i:05d}', sample_id=f'{i}-{model}',
                          generator=model, experiment_pool='development', prompt=str(i))
                     for i in range(64) for model in self.models]

    def test_fixed_complete_order(self):
        result = select_rows(list(reversed(self.rows)), self.split, self.models)
        self.assertEqual(result, self.rows)

    def test_missing_and_reserve_rejected(self):
        with self.assertRaises(ValueError):
            select_rows(self.rows[:-1], self.split, self.models)
        self.rows[0]['experiment_pool'] = 'reserve'
        with self.assertRaises(ValueError):
            select_rows(self.rows, self.split, self.models)
