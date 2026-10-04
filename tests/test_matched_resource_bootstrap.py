import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from matched_resource_bootstrap import Context
from bootstrap_audit_difference import bootstrap_differences


class BootstrapTest(unittest.TestCase):
    def setUp(self):
        self.features={str(i):dict(audited_score=.8 if i%2==0 else .2,prompt_group=str(i//2)) for i in range(8)}
        self.labels={str(i):dict(human_score_01=.2) for i in range(8)}
    def test_historical_draws_and_endpoints(self):
        first={'0','1','2'};second={'4','5','7'}
        expected=bootstrap_differences(self.features,self.labels,first,second,.25,80,6910)
        context=Context(self.features,self.labels,80,6910)
        observed,sampled=context.selections({'a':first,'b':second});actual=context.contrast(observed,sampled,'a','b')
        for metric,values in expected['metrics'].items():
            for key,value in values.items():
                if value is None:self.assertIsNone(actual['metrics'][metric][key])
                else:self.assertAlmostEqual(actual['metrics'][metric][key],value,places=12)
    def test_same_selection_zero_difference(self):
        context=Context(self.features,self.labels,20)
        observed,sampled=context.selections({'a':['0'],'b':['0']})
        self.assertEqual(context.contrast(observed,sampled,'a','b')['metrics']['error_recall']['difference_a_minus_b'],0)
    def test_empty_error_pool(self):
        labels={k:dict(human_score_01=r['audited_score']) for k,r in self.features.items()}
        context=Context(self.features,labels,20);observed,sampled=context.selections({'a':['0'],'b':['1']})
        self.assertEqual(context.contrast(observed,sampled,'a','b')['metrics']['error_recall']['skipped_replicates'],20)
    def test_wrong_membership(self):
        with self.assertRaises(ValueError):Context(self.features,{},20)
    def test_selection_outside_pool(self):
        context=Context(self.features,self.labels,20)
        with self.assertRaises(ValueError):context.selections({'a':['unknown']})
    def test_equal_but_out_of_range_scores_rejected(self):
        features={'a':dict(audited_score=2,prompt_group='g')};labels={'a':dict(human_score_01=2)}
        with self.assertRaises(ValueError):Context(features,labels,20)


if __name__=='__main__':unittest.main()
