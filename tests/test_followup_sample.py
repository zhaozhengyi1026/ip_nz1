import unittest
from scripts.freeze_fixed_pipeline_followup_sample import sample_seen


class FollowupSampleTests(unittest.TestCase):
    def setUp(self):
        self.rows = [dict(sample_id=f'{g}{i}',prompt_group=g) for g in ('a','b') for i in range(4)]
        self.groups = {'a':'cluster_a','b':'cluster_b'}

    def test_balanced_fill_and_unique(self):
        selected = sample_seen(self.rows,self.groups,set(),4)
        self.assertEqual(len({r['sample_id'] for r in selected}),4)
        self.assertEqual(sum(r['prompt_group']=='a' for r in selected),2)

    def test_reserved_pair_preserved(self):
        selected = sample_seen(self.rows,self.groups,{'a0'},3)
        self.assertIn('a0',{r['sample_id'] for r in selected})
        self.assertEqual(len(selected),3)

    def test_reject_unknown_reserve(self):
        with self.assertRaises(ValueError):
            sample_seen(self.rows,self.groups,{'unknown'},3)

    def test_small_population_not_duplicated(self):
        self.assertEqual(len(sample_seen(self.rows,self.groups,set(),20)),8)
