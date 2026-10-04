import copy
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_fresh_generation_timing import check


class TimingTest(unittest.TestCase):
    def setUp(self):
        self.calls=[dict(prompt_group='g',call_id=i,status='success',input_token_count=10,
            generated_token_count=2,max_new_tokens=1536,raw_generation='{}',inference_seconds=.1,attempt_seconds=.2)
            for i in range(1,5)]
        history=[{k:r[k] for k in ('raw_generation','input_token_count','generated_token_count','inference_seconds')} for r in self.calls]
        self.groups=[dict(prompt_group='g',first_call_id=1,last_call_id=4,status='success',wall_seconds=1.1,
            diagnostic_seconds=.1,generation_attempt_seconds=1.,result=dict(claim_generation=history[0],
            claim_repair_generations=history[1:3],question_generation=history[3]))]

    def test_complete_trace(self):
        r=check(self.groups,self.calls,['g']);self.assertEqual(r['actual_stage_attempts'],4)
        self.assertAlmostEqual(r['stage_attempt_seconds'],.8)

    def test_failed_parse_cost_retained(self):
        self.calls=self.calls[:1];self.calls[0].update(status='failure',error='invalid JSON')
        self.groups[0].update(status='failure',last_call_id=1,error='invalid JSON')
        r=check(self.groups,self.calls,['g']);self.assertEqual(r['failed_groups'],1)
        self.assertAlmostEqual(r['stage_attempt_seconds'],.2)

    def test_incomplete_grid_rejected(self):
        with self.assertRaises(ValueError):check(self.groups,self.calls,['g','missing'])

    def test_omitted_attempt_cost_rejected(self):
        self.groups[0].update(wall_seconds=.3,generation_attempt_seconds=.2)
        with self.assertRaises(ValueError):check(self.groups,self.calls,['g'])

    def test_saved_trace_mismatch(self):
        self.groups=copy.deepcopy(self.groups);self.groups[0]['result']['question_generation']['raw_generation']='changed'
        with self.assertRaises(ValueError):check(self.groups,self.calls,['g'])

    def test_call_gap_rejected(self):
        self.calls[2]['call_id']=8
        with self.assertRaises(ValueError):check(self.groups,self.calls,['g'])
