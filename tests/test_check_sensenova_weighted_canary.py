import json
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from check_sensenova_weighted_canary import check


class CanaryCheckTest(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.run=Path(self.temp.name)
        self.cohort={'samples':[dict(sample_id='s'+str(i),image_sha256='h'+str(i)) for i in range(4)]}
        (self.run/'receipt.json').write_text(json.dumps(dict(model='sensenova/SenseNova-U1.5-8B-MoT',
            revision='9feeeab8a2792514d109cd34589342a2cc1d4ab2',sample_ids=['s0','s1','s2','s3'],
            human_labels_read=False,calibration_applied=False)))
        (self.run/'load.json').write_text(json.dumps(dict(status='success',yes_ids=[7414,9454,9693,9834],
            no_ids=[902,2152,2308,2753],loading_info={})))
        (self.run/'download.json').write_text(json.dumps(dict(status='success',tensor_bytes=35065708928,
            weight_files={f'model-{i}.safetensors':dict(bytes=4383214000,sha256='a'*64) for i in range(8)})))
        logits=np.full(10000,-20,dtype=np.float32);logits[9454]=0
        probs=np.exp(logits.astype(np.float64));probs/=probs.sum()
        yp=probs[[7414,9454,9693,9834]].sum();np_=probs[[902,2152,2308,2753]].sum()
        self.rows=[]
        for i in range(4):
            np.savez_compressed(self.run/('s'+str(i)+'.npz'),first_token_logits=logits)
            self.rows.append(dict(sample_id='s'+str(i),image_sha256='h'+str(i),status='success',
                logits_file='s'+str(i)+'.npz',yes_probability=yp,no_probability=np_,yes_no_mass=yp+np_,
                normalized_yes=yp/(yp+np_),answer='Yes',input_tokens=96,output_tokens=2,grid=[[16,16]],
                image_context_tokens=64,attempt_seconds=2,preprocessing_seconds=.1,inference_seconds=1,peak_memory_bytes=100))
        self.write()

    def write(self):
        (self.run/'results.jsonl').write_text('\n'.join(json.dumps(r) for r in self.rows))

    def test_complete(self):self.assertTrue(check(self.run,self.cohort)['expansion_format_gate_passed'])
    def test_probability_tamper(self):
        self.rows[0]['yes_probability']=.5;self.write()
        with self.assertRaises(ValueError):check(self.run,self.cohort)
    def test_missing_image(self):
        self.rows.pop();self.write()
        with self.assertRaises(ValueError):check(self.run,self.cohort)
    def test_failure_retained_but_gate_rejects(self):
        self.rows[0]['status']='failure';self.write()
        with self.assertRaises(ValueError):check(self.run,self.cohort)
    def test_non_binary_not_deleted(self):
        self.rows[0]['answer']='Perhaps';self.write()
        report=check(self.run,self.cohort)
        self.assertEqual(report['non_binary_answers'],1)
        self.assertFalse(report['expansion_format_gate_passed'])
    def test_grid_mismatch(self):
        self.rows[0]['image_context_tokens']=65;self.write()
        with self.assertRaises(ValueError):check(self.run,self.cohort)
    def test_incomplete_download(self):
        (self.run/'download.json').write_text(json.dumps(dict(status='failure')))
        with self.assertRaises(ValueError):check(self.run,self.cohort)


if __name__=='__main__':unittest.main()
