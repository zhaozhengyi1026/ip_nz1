import copy
import json
import sys
import tempfile
import unittest
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_matched_resource_acquisition import check


class AcquisitionCheckTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.samples=[dict(sample_id=f's{i}',image_sha256=f'h{i}',atomic_unavailable_reason=None,
                           questions=[dict(id='a1',answer='No' if i==0 else 'Yes')]) for i in range(4)]
        self.samples[1].update(questions=[],atomic_unavailable_reason='zero_visually_verifiable_questions')
        self.cohort={'samples':self.samples}
        self.write('receipt.json',dict(smoke=True,sample_ids=['s0','s1','s2','s3'],human_labels_read=False,
            calibration_applied=False,diagnostic_io_excluded_from_acquisition_cost=True))
        self.loads=[dict(phase=phase,model=model,revision=revision,status='success',load_seconds=1,
                        yes_ids=[1],no_ids=[2],variants={'Yes':[1],'No':[2]}) for phase,model,revision in [
            ('atomic','Qwen/Qwen3-VL-8B-Instruct','0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'),
            ('extra_judge','Qwen/Qwen3.8-27B','1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0')]]
        self.write_lines('loads.jsonl',self.loads)
        self.calls={};self.blocks={}
        logits=np.full(20,-20,dtype=np.float32);logits[1]=0
        probs=np.exp(logits.astype(np.float64));probs/=probs.sum();yp,np_=float(probs[1]),float(probs[2])
        for phase in ('atomic','extra_judge'):
            self.calls[phase]=[];self.blocks[phase]=[]
            for sample in self.samples:
                unavailable=phase=='atomic' and not sample['questions']
                self.blocks[phase].append(dict(sample_id=sample['sample_id'],phase=phase,image_sha256=sample['image_sha256'],
                    planned_calls=0 if unavailable else 1,completed_calls=0 if unavailable else 1,failures=0,
                    status='unavailable_frozen_questions' if unavailable else 'success',acquisition_seconds=0 if unavailable else 1,
                    diagnostic_seconds=0 if unavailable else .2,unavailable_reason=sample['atomic_unavailable_reason'] if phase=='atomic' else None))
                if unavailable:continue
                name=phase+'-'+sample['sample_id']+'-00.npz'
                np.savez_compressed(self.root/name,first_token_logits=logits)
                self.calls[phase].append(dict(sample_id=sample['sample_id'],phase=phase,
                    question_id='a1' if phase=='atomic' else None,
                    expected_answer=sample['questions'][0]['answer'] if phase=='atomic' else 'Yes',
                    status='success',attempt_seconds=1,preprocessing_seconds=.1,inference_seconds=.5,
                    peak_memory_bytes=100,input_tokens=50,output_tokens=2,answer='Yes',logits_file=name,
                    yes_probability=yp,no_probability=np_,yes_no_mass=yp+np_,normalized_yes=yp/(yp+np_)))
        self.flush()

    def write(self,name,value):(self.root/name).write_text(json.dumps(value))
    def write_lines(self,name,rows):(self.root/name).write_text('\n'.join(json.dumps(r) for r in rows))
    def flush(self):
        for phase in self.calls:
            self.write_lines(phase+'_calls.jsonl',self.calls[phase]);self.write_lines(phase+'_blocks.jsonl',self.blocks[phase])
    def test_complete(self):
        report=check(self.root,self.cohort)
        self.assertTrue(report['smoke_expansion_gate_passed']);self.assertEqual(report['summaries'][0]['unavailable_images'],1)
    def test_missing_call(self):
        self.calls['atomic'].pop();self.flush()
        with self.assertRaises(ValueError):check(self.root,self.cohort)
    def test_cost_tamper(self):
        self.blocks['atomic'][0]['acquisition_seconds']=1.2;self.flush()
        with self.assertRaises(ValueError):check(self.root,self.cohort)
    def test_wrong_expected_no(self):
        self.calls['atomic'][0]['expected_answer']='Yes';self.flush()
        with self.assertRaises(ValueError):check(self.root,self.cohort)
    def test_probability_tamper(self):
        self.calls['extra_judge'][0]['yes_probability']=.8;self.flush()
        with self.assertRaises(ValueError):check(self.root,self.cohort)
    def test_diagnostic_not_hot_cost(self):
        self.blocks['atomic'][0]['diagnostic_seconds']=100;self.flush()
        self.assertEqual(check(self.root,self.cohort)['summaries'][0]['acquisition_seconds'],3)
    def test_nonbinary_preserved(self):
        self.calls['extra_judge'][0]['answer']='Perhaps';self.flush()
        report=check(self.root,self.cohort)
        self.assertFalse(report['smoke_expansion_gate_passed']);self.assertEqual(report['summaries'][1]['visual_calls'],4)
    def test_runtime_failure_preserved(self):
        self.calls['atomic'][0]=dict(sample_id='s0',phase='atomic',question_id='a1',expected_answer='No',
                                   status='failure',error='retained failure',attempt_seconds=1)
        self.blocks['atomic'][0].update(failures=1,status='failure');self.flush()
        report=check(self.root,self.cohort)
        self.assertEqual(report['summaries'][0]['failures'],1);self.assertFalse(report['smoke_expansion_gate_passed'])


if __name__=='__main__':unittest.main()
