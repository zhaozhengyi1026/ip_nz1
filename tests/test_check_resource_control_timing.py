import copy
import unittest
from scripts.check_resource_control_timing import validate,IDENTITIES


class ResourceResultTests(unittest.TestCase):
    def setUp(self):
        samples=[dict(sample_id=f's{i:02d}',atomic_available=i!=1,atomic_failure={'error':'fixture'} if i==1 else None,
                      questions=[] if i==1 else [dict(id='a01',answer='No')]) for i in range(64)]
        self.cohort={'samples':samples}
        self.receipt=dict(human_labels_read=False,question_generation_cost_measured=False,smoke=True,
                          sample_ids=[s['sample_id'] for s in samples[:4]],phases={k:list(v) for k,v in IDENTITIES.items()})
        self.loads=[dict(phase=p,status='success',model=m,revision=r,load_seconds=1.,yes_ids=[1],no_ids=[2])
                    for p,(m,r,_) in IDENTITIES.items()]
        self.rows={}
        for phase in IDENTITIES:
            rows=[]
            for sample in samples[:4]:
                row=dict(phase=phase,sample_id=sample['sample_id'],question_id='a01' if phase=='qwen3vl_atomic' and sample['atomic_available'] else None,
                         available=phase!='qwen3vl_atomic' or sample['atomic_available'])
                if not row['available']:
                    row.update(status='unavailable_frozen_question_failure',question_failure={'error':'fixture'})
                else:
                    row.update(status='success',expected_answer='No' if phase=='qwen3vl_atomic' else 'Yes',
                        attempt_seconds=.5,preprocessing_seconds=.1,inference_seconds=.3,
                        yes_probability=.3,no_probability=.2,yes_no_mass=.5,normalized_yes=.6,
                        input_tokens=100,output_tokens=2,answer='Yes',peak_memory_bytes=1000)
                rows.append(row)
            self.rows[phase]=rows

    def test_complete_grid_preserves_missing_questions(self):
        report=validate(self.cohort,self.receipt,self.loads,self.rows)
        self.assertEqual(report['summaries'][0]['actual_visual_attempts'],3)
        self.assertEqual(report['summaries'][0]['unavailable_images'],1)
        self.assertFalse(report['matched_cost_error_recall_comparison_completed'])

    def test_model_failure_cost_retained(self):
        self.rows['qwen3vl_atomic'][0]=dict(phase='qwen3vl_atomic',sample_id='s00',question_id='a01',
            available=True,status='failure',expected_answer='No',attempt_seconds=.8,error='fixture failure')
        report=validate(self.cohort,self.receipt,self.loads,self.rows)
        first=report['summaries'][0]
        self.assertEqual(first['failures'],1)
        self.assertAlmostEqual(first['attempt_seconds_including_failures'],1.8)

    def test_missing_duplicate_or_corrupt_probability_rejected(self):
        for change in ('missing','duplicate','math'):
            rows=copy.deepcopy(self.rows)
            if change=='missing':rows['gemma4_holistic'].pop()
            elif change=='duplicate':rows['gemma4_holistic'].append(rows['gemma4_holistic'][0])
            else:rows['gemma4_holistic'][0]['normalized_yes']=.8
            with self.assertRaises(ValueError):validate(self.cohort,self.receipt,self.loads,rows)

    def test_unavailable_does_not_get_fake_zero_time(self):
        self.rows['qwen3vl_atomic'][1]['attempt_seconds']=0
        with self.assertRaises(ValueError):validate(self.cohort,self.receipt,self.loads,self.rows)

    def test_expected_no_and_low_mass_are_not_dropped(self):
        report=validate(self.cohort,self.receipt,self.loads,self.rows)
        self.assertEqual(report['summaries'][0]['low_binary_mass_below_09'],3)
        self.rows['qwen3vl_atomic'][0]['expected_answer']='Yes'
        with self.assertRaises(ValueError):validate(self.cohort,self.receipt,self.loads,self.rows)

    def test_zero_mass_and_malformed_answer_retained(self):
        self.rows['gemma4_holistic'][0].update(yes_probability=0,no_probability=0,yes_no_mass=0,
                                              normalized_yes=None,answer='Cannot determine')
        report=validate(self.cohort,self.receipt,self.loads,self.rows)
        self.assertEqual(report['summaries'][2]['non_binary_answers'],1)
        self.assertEqual(report['summaries'][2]['successes'],4)

    def test_failed_model_load_is_not_complete_experiment(self):
        self.loads[0]['status']='failure'
        with self.assertRaises(ValueError):validate(self.cohort,self.receipt,self.loads,self.rows)


if __name__=='__main__':unittest.main()
