import sys
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from verify_matched_resource_results import same,prefix,endpoint


class IndependentTest(unittest.TestCase):
    def test_prefix_does_not_skip(self):
        blocks=[dict(sample_id=k,status='success',acquisition_seconds=v) for k,v in zip('abc',[1,8,1])]
        self.assertEqual(prefix(blocks,2,0)['acquired_ids'],['a'])
        self.assertEqual(prefix(blocks,2,0)['next_block_cost'],8)

    def test_failed_attempt_charged(self):
        blocks=[dict(sample_id='a',status='failure',acquisition_seconds=1),
                dict(sample_id='b',status='success',acquisition_seconds=1)]
        r=prefix(blocks,2,0)
        self.assertEqual(r['visited_ids'],['a','b']);self.assertEqual(r['acquired_ids'],['b'])
        self.assertEqual(r['spent_seconds'],2)

    def test_unaffordable_load(self):
        r=prefix([],1,2);self.assertFalse(r['load_affordable']);self.assertEqual(r['spent_seconds'],0)

    def test_numeric_mismatch_rejected(self):
        with self.assertRaises(ValueError):same(.1,.2)
        with self.assertRaises(ValueError):same(None,0)

    def test_no_events_defined_missing(self):
        r=endpoint(np.array([.1,.1]),np.array([False,False]),np.array([True,True]),np.array([True,False]))
        self.assertIsNone(r['error_recall']);self.assertIsNone(r['common_error_recall'])
        self.assertAlmostEqual(r['oracle_remaining_mae'],.05)

    def test_threshold_strict(self):
        r=endpoint(np.array([.25,.26]),np.array([False,True]),np.array([True,True]),np.array([True,False]))
        self.assertEqual(r['error_events'],1);self.assertEqual(r['captured_error_events'],0)
