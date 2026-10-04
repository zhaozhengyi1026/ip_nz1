import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from evaluate_matched_resource_selections import verify_rankings
import test_freeze_matched_selections as fixtures


class VerificationTest(unittest.TestCase):
    def setUp(self):
        fixture=fixtures.SelectionTest();fixture.setUp()
        self.features=fixture.features
        self.manifest={r['sample_id']:r for r in fixture.cohort['samples']}
        self.freeze=fixture.result()

    def test_complete_independent_grid(self):
        verify_rankings(self.freeze,self.features,self.manifest)

    def test_mutated_selection_rejected(self):
        cell=next(r for r in self.freeze['selections'] if r['pool']=='all' and r['human_fraction']==.2)
        cell['methods']['base_disagreement']=['d']
        with self.assertRaises(ValueError):verify_rankings(self.freeze,self.features,self.manifest)

    def test_changed_target_rejected(self):
        self.freeze['signals']['a']['audited_score']=.7
        with self.assertRaises(ValueError):verify_rankings(self.freeze,self.features,self.manifest)

    def test_duplicate_cell_rejected(self):
        self.freeze['selections'][-1]=copy.deepcopy(self.freeze['selections'][0])
        with self.assertRaises(ValueError):verify_rankings(self.freeze,self.features,self.manifest)

    def test_label_read_receipt_rejected(self):
        self.freeze['human_labels_read']=True
        with self.assertRaises(ValueError):verify_rankings(self.freeze,self.features,self.manifest)
