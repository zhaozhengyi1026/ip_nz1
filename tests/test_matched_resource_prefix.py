import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from matched_resource_prefix import allocate,common_caps


def block(identity,cost,status='success'):
    return dict(sample_id=identity,acquisition_seconds=cost,status=status,diagnostic_seconds=100.)


class PrefixTest(unittest.TestCase):
    def test_no_skip_expensive(self):
        result=allocate([block('a',1),block('b',10),block('c',1)],2)
        self.assertEqual(result['acquired_ids'],['a']);self.assertEqual(result['next_block_cost'],10)
    def test_failed_cost_charged(self):
        result=allocate([block('a',1,'failure'),block('b',1)],2)
        self.assertEqual(result['visited_ids'],['a','b']);self.assertEqual(result['acquired_ids'],['b'])
        self.assertEqual(result['spent_seconds'],2)
    def test_unavailable_zero_cost(self):
        result=allocate([block('a',0,'unavailable_frozen_questions'),block('b',1)],1)
        self.assertEqual(result['visited_ids'],['a','b']);self.assertEqual(result['acquired_ids'],['b'])
    def test_cold_charged(self):
        self.assertEqual(allocate([block('a',1),block('b',1)],2,1)['acquired_ids'],['a'])
    def test_unaffordable_load_not_launched(self):
        result=allocate([block('a',1)],1,2)
        self.assertFalse(result['load_affordable']);self.assertEqual(result['spent_seconds'],0)
    def test_exact_cap(self):self.assertEqual(allocate([block('a',1)],1)['unused_seconds'],0)
    def test_float_rounding_does_not_drop_final_block(self):
        result=allocate([block('a',.1),block('b',.2)],.3)
        self.assertEqual(result['acquired_ids'],['a','b']);self.assertEqual(result['unused_seconds'],0)
        self.assertGreater(result['floating_rounding_adjustment_seconds'],0)
    def test_symmetric_caps(self):
        a=[block('a',2),block('b',2)];j=[block('a',1),block('b',1)]
        caps=common_caps(a,j,1,2)
        self.assertEqual(caps['hot']['1.0'],2);self.assertEqual(caps['cold']['1.0'],4)
        self.assertEqual(caps,common_caps(j,a,2,1))
    def test_invalid_cost(self):
        for value in (float('nan'),-1,True):
            with self.assertRaises(ValueError):allocate([block('a',value)],10)
    def test_duplicates_and_partial_rejected(self):
        with self.assertRaises(ValueError):allocate([block('a',1),block('a',1)],10)
        with self.assertRaises(ValueError):allocate([block('a',1,'fatal_partial_block')],10)
    def test_diagnostic_not_acquisition(self):
        self.assertEqual(allocate([block('a',1)],1)['acquired_ids'],['a'])


if __name__=='__main__':unittest.main()
