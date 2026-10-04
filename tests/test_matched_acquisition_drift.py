import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_matched_acquisition_drift import compare,differences


class DriftTest(unittest.TestCase):
    def setUp(self):
        self.cohort={'samples':[dict(sample_id='s',questions=[dict(id='a1')])]}
        self.old={'results':[dict(sample_id='s',atomic_mean_raw=.8,questions=[dict(id='a1',answer='No',
                    normalized_yes_probability=.2,input_token_count=10)])]}
        self.extra=[dict(sample_id='s',normalized_yes=.3,input_tokens=20)]
        self.atomic=[dict(sample_id='s',question_id='a1',expected_answer='No',status='success',normalized_yes=.2,input_tokens=10)]
        self.judge=[dict(sample_id='s',status='success',normalized_yes=.3,input_tokens=20)]
    def result(self):return compare(self.cohort,self.old,self.extra,self.atomic,self.judge)
    def test_identical_replay(self):
        result=self.result();self.assertEqual(result['atomic_image_means']['max_absolute_difference'],0)
        self.assertEqual(result['input_token_count_changes'],{'atomic':0,'extra_judge':0})
    def test_score_drift_reported_not_hidden(self):
        self.judge[0]['normalized_yes']=.7
        self.assertAlmostEqual(self.result()['extra_judge_probabilities']['max_absolute_difference'],.4)
    def test_token_drift(self):
        self.atomic[0]['input_tokens']=11
        self.assertEqual(self.result()['input_token_count_changes']['atomic'],1)
    def test_expected_answer_change_rejected(self):
        self.atomic[0]['expected_answer']='Yes'
        with self.assertRaises(ValueError):self.result()
    def test_failure_not_partial_mean(self):
        self.atomic[0]['status']='failure'
        result=self.result();self.assertEqual(result['unsuccessful_new_calls']['atomic'],1)
        self.assertEqual(result['atomic_image_means']['comparisons'],0)
    def test_nonfinite_rejected(self):
        with self.assertRaises(ValueError):differences([('s',0,float('nan'))])


if __name__=='__main__':unittest.main()
