"""Synthetic confusion/coverage checks, not human efficacy evidence."""
import unittest
from scripts.diagnose_geneval2_errors import confusion,image_flags

class DiagnosisTests(unittest.TestCase):
    def test_direction_and_shared_image_denominators(self):
        rows=[dict(human=h,hard=j,sample_id=s,prompt_id='p') for h,j,s in [(1,1,'a'),(0,1,'a'),(1,0,'b'),(0,0,'b')]]
        r=confusion(rows)
        self.assertEqual([r[k] for k in ['tp','tn','fp','fn']],[1,1,1,1])
        self.assertEqual((r['conditions'],r['images'],r['prompts']),(4,2,1))
        self.assertEqual(r['false_accept_among_human_no'],.5)
        self.assertEqual(r['false_reject_among_human_yes'],.5)
    def test_empty_and_one_class_rates_are_undefined(self):
        self.assertIsNone(confusion([])['false_accept_among_human_no'])
        self.assertIsNone(confusion([dict(human=1,hard=0,sample_id='a',prompt_id='p')])['false_accept_among_human_no'])
    def test_local_fp_does_not_require_all_automatic_conditions_pass(self):
        r=image_flags([dict(human=0,hard=1),dict(human=1,hard=0)])
        self.assertEqual(r['fp_conditions'],1)
        self.assertEqual(r['fn_conditions'],1)
        self.assertFalse(r['hard_all_pass_but_human_fail'])
        self.assertFalse(r['hard_reject_but_human_all_pass'])
    def test_fully_accepted_image_can_hide_one_failed_condition(self):
        self.assertTrue(image_flags([dict(human=1,hard=1),dict(human=0,hard=1)])['hard_all_pass_but_human_fail'])
    def test_invalid_human_labels_rejected(self):
        with self.assertRaises(ValueError):confusion([dict(human=True,hard=1,sample_id='a',prompt_id='p')])
        with self.assertRaises(ValueError):image_flags([])

if __name__=='__main__':unittest.main()
