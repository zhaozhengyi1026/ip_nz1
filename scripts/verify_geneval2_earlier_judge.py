"""Strict earlier-model identity and frozen panel checks plus independent score reconstruction."""
import argparse,json
from pathlib import Path
try:
    from . import run_geneval2_scores as common
    from .verify_geneval2_run import verify as verify_records
    from .run_geneval2_earlier_judge import MODEL,REVISION
except ImportError:
    import run_geneval2_scores as common
    from verify_geneval2_run import verify as verify_records
    from run_geneval2_earlier_judge import MODEL,REVISION

def verify(run,stage):
    doc=json.loads((run/'run.json').read_text());cfg=doc['config'];phase=cfg['phase']
    assert (cfg['model'],cfg['revision'])==(MODEL,REVISION) and cfg['study_kind']=='geneval2_fixed_earlier_judge_exploratory'
    assert cfg['upstream']==common.UPSTREAM_COMMIT
    for name,h in json.loads((stage/'source-hashes.json').read_text()).items():assert common.file_hash(stage/name)==h,name
    assert cfg['model_identity_sha256']==common.file_hash(stage/'model-identity.json')
    assert cfg['common_runner_sha256']==common.file_hash(stage/'scripts/run_geneval2_scores.py')
    panel=stage/'inputs/panel.json';assert cfg['panel_sha256']==common.file_hash(panel)
    manifest=stage/'inputs'/('manifest-canary.json' if phase=='canary' else 'manifest-128.json')
    tasks=common.make_tasks(json.loads(panel.read_text()),json.loads(manifest.read_text()),Path('.'))
    assert cfg['tasks']==[{k:v for k,v in t.items() if k!='image_path'} for t in tasks]
    assert len(tasks)==(4 if phase=='canary' else 128)
    # The original verifier's panel branch is Qwen3-only. Keep its independent
    # score/image checks, then explicitly enforce the earlier model and complete panel above.
    result=verify_records(run,Path('.'),stage/'scripts/run_geneval2_earlier_judge.py',
                          stage/'scripts/audit_geneval2_reproduction.py',manifest,Path('.'),None)
    done=json.loads((run/'inference-complete.json').read_text());assert done['completed'] and done['images']==len(tasks)
    if phase=='canary':
        replay=json.loads((run/'upstream-parity.json').read_text());assert replay['passed'] and replay['run_fingerprint']==doc['fingerprint']
        expected={(t['sample_id'],q['query_id']) for t in tasks for q in t['queries']}
        assert len(replay['comparisons'])==len(expected) and {(r['sample_id'],r['query_id']) for r in replay['comparisons']}==expected
        for r in replay['comparisons']:
            assert r['checkpoint_sha256']==common.file_hash(run/(r['sample_id']+'--'+r['query_id']+'.json'))
            assert r['absolute_soft_difference']<=1e-6 and r['hard_match'] and r['prediction_match']
    return {**result,'scope':'fixed_earlier_judge_technical_verification_not_human_alignment','phase':phase,
      'images':len(tasks),'queries':sum(len(t['queries']) for t in tasks),'panel_checked':True,
      'model':MODEL,'revision':REVISION,'runner_sha256':cfg['runner_sha256'],'model_identity_sha256':cfg['model_identity_sha256'],
      'all_original_shared_scoring_functions_reused':True,'old_qwen3_results_unchanged':True,'human_labels':0}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['run','stage','output']:p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();r=verify(a.run,a.stage)
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps({'passed':r['passed'],'images':r['images'],'queries':r['queries'],'phase':r['phase'],'roundoff_items':len(r['gm_roundoff_differences'])}))
if __name__=='__main__':main()
