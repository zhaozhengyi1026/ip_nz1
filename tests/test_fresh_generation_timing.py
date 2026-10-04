import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from run_fresh_generation_timing import select


class CohortTest(unittest.TestCase):
    def test_first_four_fixed(self):
        c={'samples':[dict(prompt_group=str(i)) for i in range(64)]}
        self.assertEqual([r['prompt_group'] for r in select(c,4)],['0','1','2','3'])
        self.assertEqual(len(select(c,64)),64)

    def test_unsupported_scope(self):
        with self.assertRaises(ValueError):select({'samples':[]},16)

    def test_duplicate_group_rejected(self):
        with self.assertRaises(ValueError):select({'samples':[dict(prompt_group='x') for _ in range(64)]},4)
