import importlib.util
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('failure_verifier',ROOT/'scripts/verify_frozen_failure_strata.py')
CHECKER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class FrozenFailureStrataTest(unittest.TestCase):
    def setUp(self):
        self.features=[dict(sample_id=s,atomic_failure='true' if s.startswith('f') else 'false') for s in ('a','b','f1','f2')]
        self.manifest=[dict(sample_id=r['sample_id'],experiment_pool='seen') for r in self.features]
        self.freeze=dict(selections=[dict(pool='all',budget=2,selected_ids=['a','f1']),dict(pool='all',budget=2,selected_ids=['b','f1'])])

    def test_shared_failure_samples(self):
        self.assertTrue(CHECKER.check(self.freeze,self.features,self.manifest)['shared_failure_ids_verified'])

    def test_random_failure_sample_variation_rejected(self):
        self.freeze['selections'][1]['selected_ids']=['b','f2']
        with self.assertRaises(ValueError):
            CHECKER.check(self.freeze,self.features,self.manifest)

    def test_proportional_allocation_rejected(self):
        self.freeze['selections'][0]['selected_ids']=['a','b']
        with self.assertRaises(ValueError):
            CHECKER.check(self.freeze,self.features,self.manifest)

    def test_original_nested_schema(self):
        old=dict(pools={'all':dict(budgets={'b10':dict(budget=2,deterministic={'d':['a','f1']},random={'1':['b','f1']})})})
        self.assertEqual(CHECKER.check(old,self.features,self.manifest)['selection_groups'],2)


if __name__=='__main__':
    unittest.main()
