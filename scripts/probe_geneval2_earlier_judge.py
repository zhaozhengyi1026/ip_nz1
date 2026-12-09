"""Slurm-only metadata/tokenizer gate; no weight download or image inference."""
import argparse,hashlib,json,os,platform
from pathlib import Path
try:
    from .run_geneval2_scores import make_tasks,digest
except ImportError:
    from run_geneval2_scores import make_tasks,digest

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def verify_file(path,entry):
    raw=Path(path).read_bytes()
    if len(raw)!=entry['size']:raise ValueError('cached file size mismatch')
    if entry.get('lfs'):
        if hashlib.sha256(raw).hexdigest()!=entry['lfs']['sha256']:raise ValueError('cached LFS checksum mismatch')
    elif hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()!=entry['blobId']:raise ValueError('cached Git blob mismatch')

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['stage','output']:p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    if 'SLURM_JOB_ID' not in os.environ:raise ValueError('new model resources belong on Slurm')
    if a.output.exists() or not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('fresh project Temp output required')
    a.output.mkdir(parents=True)
    import torch,transformers,huggingface_hub
    from transformers import AutoProcessor,Qwen2_5_VLForConditionalGeneration
    assert transformers.__version__=='4.57.0' and torch.cuda.is_available()
    assert torch.ones(4,device='cuda').sum().item()==4
    identity=json.loads((a.stage/'model-identity.json').read_text());api=json.loads((a.stage/'model-api.json').read_text())
    assert identity['revision']==api['sha'] and identity['api_sha256']==sha(a.stage/'model-api.json')
    allowed=[r['rfilename'] for r in api['siblings'] if not r['rfilename'].endswith('.safetensors') and r['rfilename'] not in ['README.md','.gitattributes']]
    assert not any(name.endswith(('.bin','.pt','.pth')) for name in allowed)
    cache=Path('Temp/cache/geneval2-earlier-judge/hub')
    snapshot=Path(huggingface_hub.snapshot_download(repo_id=identity['model'],revision=identity['revision'],cache_dir=cache,allow_patterns=allowed,max_workers=4))
    entries={r['rfilename']:r for r in api['siblings']};files={}
    for name in allowed:verify_file(snapshot/name,entries[name]);files[name]=sha(snapshot/name)
    for name,h in identity['metadata_sha256'].items():assert files[name]==h
    processor=AutoProcessor.from_pretrained(identity['model'],revision=identity['revision'],cache_dir=cache,local_files_only=True)
    panel=json.loads((a.stage/'inputs/panel.json').read_text());manifest=json.loads((a.stage/'inputs/manifest-128.json').read_text())
    tasks=make_tasks(panel,manifest,Path('.'));groups={tuple(q['aliases']) for t in tasks for q in t['queries']}
    audit=[]
    for aliases in sorted(groups):
        ids=[processor.tokenizer.encode(s) for s in aliases]
        assert all(ids) and any(len(v)==1 for v in ids)
        audit.append({'aliases':aliases,'token_ids':ids,'repeated_first_ids':len(ids)-len({v[0] for v in ids}),
                      'multitoken_aliases':[s for s,v in zip(aliases,ids) if len(v)!=1]})
    out={'passed':True,'scope':'actual_cluster_runtime_and_tokenizer_metadata_only','model':identity['model'],'revision':identity['revision'],
      'images':len(tasks),'logical_queries':sum(len(t['queries']) for t in tasks),'weights_downloaded':False,'inference_queries':0,
      'python':platform.python_version(),'torch':torch.__version__,'transformers':transformers.__version__,'huggingface_hub':huggingface_hub.__version__,
      'gpu':torch.cuda.get_device_name(),'model_class':Qwen2_5_VLForConditionalGeneration.__name__,
      'processor_class':type(processor).__name__,'image_processor':processor.image_processor.to_dict(),
      'chat_template_sha256':digest(processor.chat_template),'cached_metadata_sha256':files,'alias_groups':audit,
      'native_generation_config':json.loads((snapshot/'generation_config.json').read_text()),'stage_identity_sha256':sha(a.stage/'model-identity.json')}
    with (a.output/'probe.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps({'passed':True,'model':out['model'],'revision':out['revision'],'queries':out['logical_queries'],'alias_groups':len(audit),'multitoken_aliases':[r['multitoken_aliases'] for r in audit]}))
if __name__=='__main__':main()
