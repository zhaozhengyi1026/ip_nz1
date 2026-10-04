import copy
import math
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from freeze_matched_resource_selections import build,raw_score


class SelectionTest(unittest.TestCase):
    def setUp(self):
        self.cohort={'samples':[dict(sample_id=k,experiment_pool='test_seen_generators' if i<2 else 'test_heldout_generator')
                                for i,k in enumerate('abcd')]}
        self.features={k:dict(audited_score='0.8',disagreement='0.2') for k in 'abcd'}
        self.blocks={'atomic':[dict(sample_id=k,status='success',acquisition_seconds=v) for k,v in zip('abcd',[1,1,10,1])],
                     'extra_judge':[dict(sample_id=k,status='success',acquisition_seconds=1) for k in 'abcd']}
        self.calls={p:[dict(sample_id=k,status='success',expected_answer='Yes',normalized_yes=.6) for k in 'abcd'] for p in self.blocks}
        self.loads={'atomic':1,'extra_judge':1}
        self.models={p:dict(method='logistic',intercept=0,slope=1) for p in self.blocks}

    def result(self):return build(self.cohort,self.features,self.blocks,self.calls,self.loads,self.models)
    def test_full_grid(self):
        result=self.result();self.assertEqual(len(result['allocations']),6);self.assertEqual(len(result['selections']),54)
        self.assertEqual(result['fixed_alpha'],.25);self.assertFalse(result['human_labels_read'])
        self.assertEqual(set(result['selections'][0]['methods']),{'base_disagreement','atomic_discrepancy','extra_discrepancy','combined_atomic','combined_extra'})
    def test_expected_no_inversion(self):
        self.assertAlmostEqual(raw_score([dict(status='success',expected_answer='No',normalized_yes=.9)],True),.1)
    def test_failed_incomplete_no_partial_mean(self):
        self.assertIsNone(raw_score([dict(status='failure')],True));self.assertIsNone(raw_score([],True))
        self.assertIsNone(raw_score([dict(status='success',normalized_yes=.9),dict(status='failure')],True))
    def test_unacquired_score_not_used(self):
        first=self.result();self.calls['atomic'][2]['normalized_yes']=0.;self.calls['atomic'][3]['normalized_yes']=1.
        second=self.result()
        def cell(result):return next(r for r in result['selections'] if r['config']=='hot/1' and r['pool']=='all' and r['human_fraction']==.2)
        for method in ('atomic_discrepancy','combined_atomic'):self.assertEqual(cell(first)['methods'][method],cell(second)['methods'][method])
        allocation=next(r for r in second['allocations'] if r['config']=='hot/1')
        self.assertEqual(allocation['channels']['atomic']['acquired_ids'],['a','b'])
        self.assertEqual(allocation['fallback_ids']['atomic'],['c','d'])
    def test_tie_sample_id(self):
        result=self.result();cell=next(r for r in result['selections'] if r['pool']=='all' and r['human_fraction']==.2)
        self.assertEqual(cell['methods']['base_disagreement'],['a'])
    def test_missing_input_rejected(self):
        del self.features['d']
        with self.assertRaises(ValueError):self.result()
    def test_invalid_probability(self):
        with self.assertRaises(ValueError):raw_score([dict(status='success',expected_answer='Yes',normalized_yes=float('nan'))],True)
    def test_original_target_not_recomputed(self):
        self.assertEqual(self.result()['signals']['a']['audited_score'],.8)
        self.assertTrue(self.result()['original_target_unchanged'])


if __name__=='__main__':unittest.main()
