"""Download fixed official weights on Slurm and replay the unchanged evaluator on bridge history.

Primary uses the original 1.4.0 color helper; 1.6.2 is a separate sensitivity.
"""
import argparse,hashlib,importlib.util,json,os,shutil,types,urllib.request
from contextlib import contextmanager
from pathlib import Path

DETECTOR='mask2former_swin-s-p4-w7-224_lsj_8x2_50e_coco'
DETECTOR_SHA='743b7d99015f1224c6d57fd4b14d04b15cc8ec72ae7ee7831e7c71d8873b7a54'
DETECTOR_URL='https://download.openmmlab.com/mmdetection/v2.0/mask2former/'+DETECTOR+'/'+DETECTOR+'_20220504_001756-743b7d99.pth'
CLIP_SHA='b8cca3fd41ae0c99ba7e8951adf17d267cdb84cd88be6f7c2e0eca1737a03836'
CLIP_URL='https://openaipublic.azureedge.net/clip/models/'+CLIP_SHA+'/ViT-L-14.pt'

def sha(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as f:
        for chunk in iter(lambda:f.read(1024*1024),b''):h.update(chunk)
    return h.hexdigest()
def publish(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)
def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
def weight(url,target,expected,out,limit):
    target=Path(target);meta=target.with_suffix(target.suffix+'.identity.json')
    if target.exists():
        if not meta.exists():raise ValueError('unverified pre-existing model cache')
        r=json.loads(meta.read_text());assert r['source_url']==url and sha(target)==r['sha256'] and r['sha256'].startswith(expected)
        return r
    partial=out/(target.name+'.download')
    h=hashlib.sha256();size=0
    with urllib.request.urlopen(url,timeout=60) as r,partial.open('xb') as f:
        while True:
            b=r.read(1024*1024)
            if not b:break
            size+=len(b)
            if size>limit:raise ValueError('model size bound exceeded')
            h.update(b);f.write(b)
    digest=h.hexdigest()
    if not digest.startswith(expected):raise ValueError('official model checksum mismatch')
    target.parent.mkdir(parents=True,exist_ok=True)
    with partial.open('rb') as source,target.open('xb') as dest:shutil.copyfileobj(source,dest)
    result={'source_url':url,'sha256':digest,'bytes':size,'path':str(target),
            'published_digest_rule':'full_sha256' if len(expected)==64 else 'published_sha256_prefix_8',
            'published_digest':expected,'subsequent_replays_require_actual_full_sha256':True}
    publish(meta,result);return result

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--manifest',type=Path);p.add_argument('--expected-images',type=int,default=12)
    a=p.parse_args();stage=a.stage;out=a.output
    if not out.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('project Temp output required')
    if 'SLURM_JOB_ID' not in os.environ:raise ValueError('downloads and GPU evaluation require Slurm')
    out.mkdir(parents=True,exist_ok=False);phase='weights'
    try:
        cache=Path('Temp/cache/original-geneval-pretrained')
        print(json.dumps({'stage':'official_weight_download'}),flush=True)
        detector=weight(DETECTOR_URL,cache/'detector'/(DETECTOR+'.pth'),DETECTOR_SHA,out,800000000)
        clip=weight(CLIP_URL,cache/'clip/ViT-L-14.pt',CLIP_SHA,out,1100000000)
        publish(out/'weights.json',{'detector':detector,'clip':clip})
        phase='model_initialization'
        import torch,mmcv,mmdet,open_clip,numpy as np
        assert torch.__version__=='2.0.1+cu118' and torch.cuda.is_available()
        assert os.environ['CUBLAS_WORKSPACE_CONFIG']==':4096:8'
        # Torch2.0's detector positional-encoding cumsum rejects strict mode; do not replace its operator.
        torch.use_deterministic_algorithms(False);torch.backends.cudnn.deterministic=True;torch.backends.cudnn.benchmark=False
        torch.manual_seed(6910);torch.cuda.manual_seed_all(6910)
        cfg=Path(mmdet.__file__).parent/'.mim/configs/mask2former'/('mask2former_swin-s-p4-w7-224_lsj_8x2_50e_coco.py')
        if not cfg.is_file():raise ValueError('frozen Mask2Former config missing')
        original=load(stage/'upstream/evaluate_images.py','original_geneval_evaluator')
        # Only provide an explicit project cache; identifier, preprocessing and weights stay upstream defaults.
        actual_create=open_clip.create_model_and_transforms
        original.open_clip=types.SimpleNamespace(
            create_model_and_transforms=lambda *args,**kwargs:actual_create(*args,**kwargs,cache_dir=str(cache/'clip')),
            get_tokenizer=open_clip.get_tokenizer)
        original.args=argparse.Namespace(model_config=str(cfg),model_path=str(cache/'detector'),options={})
        original.object_detector,(original.clip_model,original.transform,original.tokenizer),original.classnames=original.load_models(original.args)
        aliases={'computer mouse':'mouse','tv remote':'remote','computer keyboard':'keyboard'}
        expected=[aliases.get(c,c) for c in original.classnames]
        assert tuple(original.object_detector.CLASSES[:len(expected)])==tuple(expected)
        publish(out/'model-classes.json',{'upstream_class_names':original.classnames,
                'checkpoint_class_names':list(original.object_detector.CLASSES),
                'label_spelling_aliases_only':aliases,'class_ids_reordered':False})
        original.THRESHOLD=.3;original.COUNTING_THRESHOLD=.9;original.MAX_OBJECTS=16;original.NMS_THRESHOLD=1.;original.POSITION_THRESHOLD=.1
        manifest_path=a.manifest or stage/'historical-manifest.json'
        manifest=json.loads(manifest_path.read_text())
        assert a.expected_images>0 and len(manifest)==a.expected_images and len({r['sample_id'] for r in manifest})==a.expected_images
        for r in manifest:assert sha(r['image_path'])==r['image_sha256']
        helpers={}
        protocol=json.loads((stage/'protocol/probe.json').read_text())
        for v in ['1.4.0','1.6.2']:
            path=stage/'protocol'/('zeroshot_classification-'+v+'.py')
            assert sha(path)==protocol['clip_benchmark_versions'][v]['source_sha256']
            h=load(path,'color_'+v.replace('.','_'));h.tqdm=lambda values,*args,**kw:values;helpers[v]=h
        passes={}
        @contextmanager
        def strict_color():
            previous=torch.are_deterministic_algorithms_enabled()
            torch.use_deterministic_algorithms(True)
            try:yield
            finally:torch.use_deterministic_algorithms(previous)
        phase='historical_real_image_replay'
        for name,version in [('legacy_primary','1.4.0'),('legacy_repeat','1.4.0'),('modern_sensitivity','1.6.2')]:
            print(json.dumps({'stage':phase,'pass':name}),flush=True)
            helper=helpers[version];traces=[]
            def zero_shot_classifier(*args,**kwargs):
                with strict_color():return helper.zero_shot_classifier(*args,**kwargs)
            def run_classification(*args,**kwargs):
                with strict_color():pred,true=helper.run_classification(*args,**kwargs)
                traces.append(pred.detach().float().cpu().numpy().tolist())
                return pred,true
            original.zsc=types.SimpleNamespace(zero_shot_classifier=zero_shot_classifier,run_classification=run_classification)
            original.COLOR_CLASSIFIERS={};rows=[]
            for r in manifest:
                traces.clear()
                result=original.evaluate_image(r['image_path'],r['metadata'])
                row={'sample_id':r['sample_id'],'source':r['source'],'prompt_id':r['prompt_id'],
                     'image_sha256':r['image_sha256'],'result':result,'color_logits':list(traces)}
                rows.append(row)
                print(json.dumps({'stage':'scored','pass':name,'sample_id':r['sample_id']}),flush=True)
            publish(out/(name+'.json'),rows);passes[name]=rows
        comparisons={}
        for left,right in [('legacy_primary','legacy_repeat'),('legacy_primary','modern_sensitivity')]:
            comparisons[left+'_vs_'+right]={'record_equal':all(x['result']==y['result'] for x,y in zip(passes[left],passes[right])),
                'correct_equal':all(x['result']['correct']==y['result']['correct'] for x,y in zip(passes[left],passes[right])),
                'color_logits_exact':all(x['color_logits']==y['color_logits'] for x,y in zip(passes[left],passes[right]))}
        provenance={'kind':'pretrained_original_method_compatibility_bridge_technical_replay_not_drift_result',
          'completed':True,'images':len(manifest),'passes':3,'manifest_sha256':sha(manifest_path),
          'weights':{'detector_sha256':detector['sha256'],'clip_sha256':clip['sha256']},
          'upstream_sha256':sha(stage/'upstream/evaluate_images.py'),'config_sha256':sha(cfg),
          'worker_sha256':sha(__file__),'torch':torch.__version__,'mmcv':mmcv.__version__,'mmdet':mmdet.__version__,
          'gpu':torch.cuda.get_device_name(0),'primary_color_helper':'1.4.0_original_source','comparisons':comparisons,
          'deterministic_controls':{'clip_strict_algorithms':True,'detector_strict_algorithms':False,'cudnn_deterministic':True},
          'CUBLAS_WORKSPACE_CONFIG':os.environ['CUBLAS_WORKSPACE_CONFIG'],
          'thresholds':{'threshold':.3,'counting_threshold':.9,'max_objects':16,'max_overlap':1.,'position_threshold':.1},
          'clip_transform':str(original.transform),'human_labels':0,'original_runtime_bitwise_reproduction_claim':False}
        publish(out/'result.json',provenance);print(json.dumps(provenance),flush=True)
    except Exception as error:
        publish(out/'failure.json',{'phase':phase,'exception':type(error).__name__,'message':str(error)})
        raise

if __name__=='__main__':main()
