import math
import unittest

from scripts import diagnose_geneval2_gap_mechanism as d
from scripts import analyze_geneval2_budget_audit as a


def row(sid, source, p, g, hard):
    return {'sample_id': sid, 'prompt_id': sid, 'source': source, 'scores': {j: {'vqa': p, 'gm': g, 'hard': hard} for j in a.JUDGES}}


class MechanismTests(unittest.TestCase):
    def test_duplicate_full_atom_list_preserves_gm(self):
        values = [.01, .4, .95]
        self.assertAlmostEqual(d.geometric(values), d.geometric(values * 2), places=15)
        self.assertEqual(d.geometric([0., .4]), 0.)
        self.assertNotEqual(d.geometric(values), math.prod(values))

    def test_direction_control_is_not_global_low_gm(self):
        rows = [row('correct-no', 'sdxl', .001, .001, 0), row('accepted', 'qwen_image', .9, .2, 1)]
        details = {r['sample_id']: {j: {'hard_all_atoms': 0} for j in a.JUDGES} for r in rows}
        controls = d.control_orders(rows, a.JUDGES[0], details)
        self.assertEqual(controls['yes_then_low_gm'][0], 1)
        self.assertEqual(controls['hard_conflict'][0], 1)
        self.assertEqual(a.rankings(rows, a.JUDGES[0])['low_gm'][0], 0)

    def test_within_source_ranks_remove_monotone_source_offset(self):
        rows = [row('a', 'sdxl', .001, .002, 0), row('b', 'sdxl', .002, .001, 0), row('c', 'qwen_image', .8, .9, 1), row('e', 'qwen_image', .9, .8, 1)]
        self.assertEqual(d.grouped_rank_gap(rows, a.JUDGES[0]), [1., 1., 1., 1.])
        singleton = [rows[0], rows[2]]
        self.assertEqual(d.grouped_rank_gap(singleton, a.JUDGES[0]), [0., 0.])

    def test_positive_gap_identity_and_empty_group(self):
        p, g = .999, .1
        self.assertAlmostEqual(abs(p - g), (1 - g) - (1 - p))
        self.assertIsNone(d.median([]))
        self.assertEqual(d.median([4., 2.]), 3.)


if __name__ == '__main__':
    unittest.main()
