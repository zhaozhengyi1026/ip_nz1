"""Fixed earlier-judge adaptation; inherit the existing exact one-token scoring path."""
import argparse,json,os,platform,time,uuid
from pathlib import Path
try:
    from . import run_geneval2_scores as common
    from .audit_geneval2_reproduction import selected_upstream_functions
except ImportError:
    import run_geneval2_scores as common
    from audit_geneval2_reproduction import selected_upstream_functions

MODEL='Qwen/Qwen2.5-VL-7B-Instruct'
REVISION='cc594898137f460bfe9f0759e9844b3ce807cfb5'
CACHE=Path('Temp/cache/geneval2-earlier-judge/hub')

def acquire(stage,output,offline):
    from huggingface_hub import snapshot_download
    identity=json.loads((stage/'model-identity.json').read_text());api=json.loads((stage/'model-api.json').read_text())
    assert (identity['model'],identity['revision'])==(MODEL,REVISION) and identity['api_sha256']==common.file_hash(stage/'model-api.json')
    names=[r['rfilename'] for r in api['siblings'] if r['rfilename'] not in ['README.md','.gitattributes']]
    snapshot=Path(snapshot_download(repo_id=MODEL,revision=REVISION,cache_dir=CACHE,allow_patterns=names,max_workers=2,local_files_only=offline,token=False))
    started=time.perf_counter();weights={}
    for name,expected in identity['weights'].items():
        path=snapshot/name;actual={'sha256':common.file_hash(path),'bytes':path.stat().st_size}
        if actual!=expected:raise ValueError('fixed official weight checksum mismatch: '+name)
        weights[name]=actual
    for name,h in identity['metadata_sha256'].items():assert common.file_hash(snapshot/name)==h,name
    result={'model':MODEL,'revision':REVISION,'weights':weights,'verification_seconds':time.perf_counter()-started,
            'snapshot':str(snapshot),'identity_sha256':common.file_hash(stage/'model-identity.json')}
    receipt=output/'weights-verification.json'
    if receipt.exists():
        prior=json.loads(receipt.read_text());assert all(prior[k]==result[k] for k in ['model','revision','weights','identity_sha256'])
    else:common.publish(receipt,result)
    print(json.dumps({'stage':'fixed_weights_verified','shards':len(weights),'bytes':sum(r['bytes'] for r in weights.values())}),flush=True)
    return result

class EarlierBackend(common.QwenBackend):
    # run() is inherited unchanged: templates, generation arguments and score math stay identical.
    def __init__(self):
        import torch,transformers
        from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration
        assert transformers.__version__=='4.57.0' and torch.cuda.is_available()
        self.torch=torch
        self.processor=AutoProcessor.from_pretrained(MODEL,revision=REVISION,cache_dir=CACHE,local_files_only=True)
        self.model=Qwen2_5_VLForConditionalGeneration.from_pretrained(MODEL,revision=REVISION,cache_dir=CACHE,
                      local_files_only=True,dtype='auto',device_map='auto').eval()
        self.environment={'torch':torch.__version__,'transformers':transformers.__version__,'cuda':torch.version.cuda,
          'python':platform.python_version(),'gpu':torch.cuda.get_device_name(),'model':MODEL,'revision':REVISION,
          'model_class':type(self.model).__name__,'processor_class':type(self.processor).__name__,'dtype':str(self.model.dtype),
          'image_processor':self.processor.image_processor.to_dict(),'chat_template_sha256':common.digest(self.processor.chat_template),
          'native_generation_config':self.model.generation_config.to_dict(),'inherited_inference_source_sha256':common.file_hash(Path(common.__file__)),
          'generation_overrides':{'max_new_tokens':1,'do_sample':False,'output_scores':True,'return_dict_in_generate':True}}

def parity(backend,tasks,scoring,stage,output):
    path=stage/'upstream/evaluation.py'
    if common.file_hash(path)!='90791e35321a1a2bf65366517dd60f39037f90435490eb122c0027b52d42cda9':raise ValueError('frozen upstream changed')
    scope=selected_upstream_functions(path.read_text(encoding='utf-8'),{'construct_message_with_image','send_message_with_image'})
    scope.update(torch=backend.torch,qwen_processor=backend.processor,qwen_model=backend.model)
    rows=[]
    for task in tasks:
        for query in task['queries']:
            record=json.loads((scoring/(task['sample_id']+'--'+query['query_id']+'.json')).read_text())
            prediction,soft=scope['send_message_with_image'](query['text'],task['image_path'],answer_list=query['aliases'])
            rows.append({'sample_id':task['sample_id'],'query_id':query['query_id'],
              'checkpoint_sha256':common.file_hash(scoring/(task['sample_id']+'--'+query['query_id']+'.json')),
              'absolute_soft_difference':abs(soft-record['scores']['official_soft']),
              'prediction_match':prediction==record['prediction'],
              'hard_match':int(prediction.lower() in query['aliases'])==record['scores']['official_hard']})
    passed=all(r['absolute_soft_difference']<=1e-6 and r['prediction_match'] and r['hard_match'] for r in rows)
    common.publish(output,{'passed':passed,'scope':'same_fixed_earlier_backend_original_function_replay_not_human_validation',
                          'comparisons':rows,'upstream_sha256':common.file_hash(path),'model':MODEL,'revision':REVISION,
                          'run_fingerprint':json.loads((scoring/'run.json').read_text())['fingerprint']})
    if not passed:raise ValueError('earlier backend upstream parity failed')
    return len(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['stage','output','tokenizer-gate']:p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--phase',choices=['canary','full'],required=True)
    p.add_argument('--canary-gate',type=Path)
    p.add_argument('--resume',action='store_true')
    a=p.parse_args()
    if 'SLURM_JOB_ID' not in os.environ:raise ValueError('downloads and model execution require Slurm')
    if not a.output.resolve().is_relative_to(Path('Temp').resolve()) or (a.output.exists() and not a.resume):raise ValueError('fresh project Temp output or exact explicit resume required')
    gate=json.loads(a.tokenizer_gate.read_text());identity=a.stage/'model-identity.json'
    if not gate['passed'] or gate['revision']!=REVISION or gate['stage_identity_sha256']!=common.file_hash(identity):raise ValueError('tokenizer gate mismatch')
    for name,h in json.loads((a.stage/'source-hashes.json').read_text()).items():assert common.file_hash(a.stage/name)==h,name
    if a.phase=='full':
        if a.canary_gate is None:raise ValueError('full scoring requires independently checked canary')
        canary=json.loads(a.canary_gate.read_text())
        assert canary['passed'] and canary['phase']=='canary' and canary['images']==4 and canary['queries']==30
        assert canary['runner_sha256']==common.file_hash(Path(__file__)) and canary['model_identity_sha256']==common.file_hash(identity)
    manifest=a.stage/'inputs'/('manifest-canary.json' if a.phase=='canary' else 'manifest-128.json')
    panel=a.stage/'inputs/panel.json'
    tasks=common.make_tasks(json.loads(panel.read_text()),json.loads(manifest.read_text()),Path('.'))
    assert len(tasks)==(4 if a.phase=='canary' else 128)
    config={'schema_version':1,'study_kind':'geneval2_fixed_earlier_judge_exploratory','model':MODEL,'revision':REVISION,
      'upstream':common.UPSTREAM_COMMIT,'runner_sha256':common.file_hash(Path(__file__)),
      'helpers_sha256':common.file_hash(a.stage/'scripts/audit_geneval2_reproduction.py'),
      'common_runner_sha256':common.file_hash(Path(common.__file__)),'model_identity_sha256':common.file_hash(identity),
      'panel_sha256':common.file_hash(panel),'manifest_sha256':common.file_hash(manifest),'phase':a.phase,
      'tokenizer_gate_sha256':common.file_hash(a.tokenizer_gate),'canary_gate_sha256':common.file_hash(a.canary_gate) if a.canary_gate else None,
      'tasks':[{k:v for k,v in t.items() if k!='image_path'} for t in tasks]}
    fingerprint=common.digest(config)
    if a.resume:
        assert json.loads((a.output/'run.json').read_text())=={'fingerprint':fingerprint,'config':config},'resume source/input/gates changed'
    else:
        a.output.mkdir(parents=True,exist_ok=False);common.publish(a.output/'run.json',{'fingerprint':fingerprint,'config':config})
    backend=None
    def ensure_backend():
        nonlocal backend
        if backend is None:
            acquire(a.stage,a.output,offline=a.phase=='full');backend=EarlierBackend()
            runtime=a.output/'runtime.json'
            if runtime.exists():assert json.loads(runtime.read_text())==backend.environment,'resume runtime changed'
            else:common.publish(runtime,backend.environment)
        return backend
    summaries=[]
    for task in tasks:
        records=[];item={k:task[k] for k in ['sample_id','prompt_id','generator','image_sha256']}
        for query in task['queries']:
            path=a.output/(task['sample_id']+'--'+query['query_id']+'.json')
            record=common.read_checkpoint(path,fingerprint,query,item)
            if record is None:
                result=ensure_backend().run(query,task['image_path'])
                record={'fingerprint':fingerprint,'identity':item,'query':query,**result};record['record_hash']=common.digest(record)
                common.publish(path,record)
            records.append(record)
        atoms=[r['scores'] for r in records[1:]]
        summaries.append({'sample_id':task['sample_id'],'prompt_id':task['prompt_id'],'generator':task['generator'],
          'official':{'vqascore':records[0]['scores']['official_soft'],'tifa':sum(s['official_hard'] for s in atoms)/len(atoms),**common.aggregate([s['official_soft'] for s in atoms])},
          'sensitivity_single_token':{'vqascore':records[0]['scores']['single_token_soft'],
            'normalized_tifa':sum(s['normalized_hard'] for s in atoms)/len(atoms),**common.aggregate([s['single_token_soft'] for s in atoms])}})
        print(json.dumps({'stage':'image_scored','sample_id':task['sample_id'],'completed_images':len(summaries),'planned_images':len(tasks)}),flush=True)
    summary={'fingerprint':fingerprint,'images':summaries};summary_path=a.output/'summary-complete.json'
    if summary_path.exists():assert json.loads(summary_path.read_text())==summary
    else:common.publish(summary_path,summary)
    replays=0;parity_path=a.output/'upstream-parity.json'
    if a.phase=='canary':
        if parity_path.exists():
            prior=json.loads(parity_path.read_text());assert prior['passed'] and prior['run_fingerprint']==fingerprint
            replays=len(prior['comparisons'])
        else:replays=parity(ensure_backend(),tasks,a.output,a.stage,parity_path)
    done={'completed':True,'phase':a.phase,'images':len(tasks),'queries':sum(len(t['queries']) for t in tasks),
                   'technical_replay_queries':replays,'model':MODEL,'revision':REVISION,'runner_sha256':config['runner_sha256'],
                   'model_identity_sha256':config['model_identity_sha256'],'human_labels':0}
    done_path=a.output/'inference-complete.json'
    if done_path.exists():assert json.loads(done_path.read_text())==done
    else:common.publish(done_path,done)
    print(json.dumps({'completed':True,'phase':a.phase,'images':len(tasks),'technical_replay_queries':replays}),flush=True)

if __name__=='__main__':main()
