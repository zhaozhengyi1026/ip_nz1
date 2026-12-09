"""Synthetic checkpoint/resume checks; never load weights or create research evidence."""
import json,os,sys,unittest,uuid
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from scripts import run_geneval2_earlier_judge as runner

class EarlierRunnerTests(unittest.TestCase):
    def test_scoring_path_inherited_without_math_change(self):
        self.assertIs(runner.EarlierBackend.run,runner.common.QwenBackend.run)

    def test_partial_resume_and_completed_resume_need_no_new_model(self):
        root=Path('Temp/runs')/datetime.now().strftime('%Y%m%d')/('earlier-runner-synthetic-'+uuid.uuid4().hex)
        stage=root/'stage';(stage/'inputs').mkdir(parents=True);(stage/'scripts').mkdir()
        helper=stage/'scripts/audit_geneval2_reproduction.py';helper.write_bytes(b'# synthetic helper identity, not executed')
        (stage/'source-hashes.json').write_text('{}',encoding='utf-8')
        (stage/'model-identity.json').write_text(json.dumps({'model':runner.MODEL,'revision':runner.REVISION}),encoding='utf-8')
        gate=root/'synthetic-tokenizer-gate.json';gate.write_text(json.dumps({'passed':True,'revision':runner.REVISION,
          'stage_identity_sha256':runner.common.file_hash(stage/'model-identity.json')}),encoding='utf-8')
        panel=[];manifest=[]
        for i,n in enumerate([7,6]):
            pid='synthetic-p'+str(i)
            panel.append({'prompt_id':pid,'prompt':'synthetic visual prompt '+str(i),'atom_count':3,
              'skills':['object']*n,'vqa_list':[['Is synthetic object '+str(j)+' visible?','Yes'] for j in range(n)]})
            for g in ['synthetic-a','synthetic-b']:
                image=root/(g+'-'+pid+'.bin');image.write_bytes(b'SYNTHETIC_NONIMAGE_TEST_INPUT')
                manifest.append({'sample_id':g+'-'+pid,'prompt_id':pid,'generator':g,'image_path':image.as_posix()})
        (stage/'inputs/panel.json').write_text(json.dumps(panel),encoding='utf-8')
        (stage/'inputs/manifest-canary.json').write_text(json.dumps(manifest),encoding='utf-8')
        output=root/'synthetic-scoring';calls=[]
        class Fake:
            def __init__(self):self.environment={'kind':'synthetic_test_not_real_inference'};self.count=0
            def run(self,query,path):
                self.count+=1;calls.append(query['query_id'])
                if interrupt[0] and self.count==4:raise RuntimeError('synthetic interruption')
                ids=[[i+10] for i in range(len(query['aliases']))];masses={i+10:.1 for i in range(len(ids))}
                return {'prediction':'Yes','token_ids':ids,'token_masses':{str(k):v for k,v in masses.items()},
                  'scores':runner.common.score_candidates('Yes',query['aliases'],ids,masses),'inference_seconds':0}
        def replay(backend,tasks,scoring,stage,path):
            runner.common.publish(path,{'passed':True,'run_fingerprint':json.loads((scoring/'run.json').read_text())['fingerprint'],
                'scope':'synthetic_test_not_upstream_inference','comparisons':[{'synthetic':True}]*30})
            return 30
        argv=['earlier-runner','--stage',str(stage),'--output',str(output),'--tokenizer-gate',str(gate),'--phase','canary']
        interrupt=[True]
        with patch.dict(os.environ,{'SLURM_JOB_ID':'SYNTHETIC'}),patch.object(runner,'acquire'),patch.object(runner,'EarlierBackend',Fake),patch.object(runner,'parity',replay):
            with patch.object(sys,'argv',argv),self.assertRaisesRegex(RuntimeError,'synthetic interruption'):runner.main()
            old={p.name:p.read_bytes() for p in output.glob('*--*.json')};self.assertEqual(len(old),3)
            interrupt[0]=False
            with patch.object(sys,'argv',argv+['--resume']):runner.main()
            self.assertEqual(len(list(output.glob('*--*.json'))),30)
            for name,data in old.items():self.assertEqual((output/name).read_bytes(),data)
            with patch.object(sys,'argv',argv+['--resume']),patch.object(runner,'EarlierBackend',side_effect=AssertionError('completed resume must not load model')):runner.main()
        self.assertTrue(json.loads((output/'inference-complete.json').read_text())['completed'])

if __name__=='__main__':unittest.main()
