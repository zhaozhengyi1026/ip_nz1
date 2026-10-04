import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from freeze_genai_prompt_split import split_clusters


class SplitTests(unittest.TestCase):
    def test_components_indivisible_and_order_invariant(self):
        clusters = [['a','b'], ['c'], ['d','e'], ['f'], ['g']]
        dev, reserve = split_clusters(clusters)
        self.assertEqual((dev,reserve), split_clusters([list(reversed(c)) for c in reversed(clusters)]))
        self.assertEqual(len(dev), 1)
        self.assertEqual(sorted(dev + reserve), sorted(clusters))
        self.assertFalse({k for c in dev for k in c} & {k for c in reserve for k in c})

    def test_overlap_rejected(self):
        with self.assertRaises(ValueError):
            split_clusters([['a','b'], ['b','c']])
