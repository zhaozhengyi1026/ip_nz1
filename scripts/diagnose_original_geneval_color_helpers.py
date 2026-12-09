"""Symmetric same-helper and cross-helper controls using random ViT-L-14 weights only."""
import argparse,hashlib,importlib.util,json,os
from pathlib import Path
import torch
import open_clip

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
    m.tqdm=lambda x,*a,**kw:x
    return m

def compare(a,b):
    a=a.detach().float().cpu();b=b.detach().float().cpu()
    return {'exact':torch.equal(a,b),'within_original_tolerance':bool(torch.isclose(a,b,rtol=1e-5,atol=1e-6).all()),
            'max_abs_delta':float((a-b).abs().max()),'argmax_equal':torch.equal(a.argmax(-1),b.argmax(-1))}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--deterministic',action='store_true')
    a=p.parse_args()
    if a.deterministic:
        assert os.environ.get('CUBLAS_WORKSPACE_CONFIG')==':4096:8'
        torch.use_deterministic_algorithms(True)
        torch.backends.cudnn.deterministic=True
        torch.backends.cudnn.benchmark=False
    if not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('project Temp output required')
    a.output.mkdir(parents=True,exist_ok=False)
    protocol=a.stage/'protocol';doc=json.loads((protocol/'probe.json').read_text())
    helpers={}
    for v in ['1.4.0','1.6.2']:
        path=protocol/('zeroshot_classification-'+v+'.py')
        assert hashlib.sha256(path.read_bytes()).hexdigest()==doc['clip_benchmark_versions'][v]['source_sha256']
        helpers[v]=load(path,'helper_'+v.replace('.','_'))
    assert torch.__version__=='2.0.1+cu118' and torch.cuda.is_available()
    torch.manual_seed(6910);torch.cuda.manual_seed_all(6910)
    model,_,_=open_clip.create_model_and_transforms('ViT-L-14',pretrained=None,device='cuda');model.eval()
    tokenizer=open_clip.get_tokenizer('ViT-L-14')
    classes=['red','orange','yellow','green','blue','purple','pink','brown','black','white']
    templates=['a photo of a {c} car','a photo of a {c}-colored car','a photo of a {c} object']
    images=torch.randn(2,3,224,224)
    def classifier(v,amp=True):return helpers[v].zero_shot_classifier(model,tokenizer,classes,templates,'cuda',amp=amp)
    def predict(v,c,amp=True):
        loader=torch.utils.data.DataLoader(torch.utils.data.TensorDataset(images,torch.tensor([0,1])),batch_size=2)
        return helpers[v].run_classification(model,c,loader,'cuda',amp=amp)[0]
    c={};first={};own=[];shared=[]
    with torch.inference_mode():
        for v in helpers:
            c[v]=classifier(v);first[v]=predict(v,c[v])
        for v in ['1.4.0','1.6.2','1.4.0','1.6.2']:
            own.append((v,predict(v,c[v])));shared.append((v,predict(v,c['1.4.0'])))
        repeat_c={v:classifier(v) for v in helpers}
        full_c={v:classifier(v,False) for v in helpers}
        full_p={v:predict(v,full_c[v],False) for v in helpers}
    result={'kind':'color_helper_order_repeat_and_precision_diagnostic_not_pretrained_validation','completed':True,
        'torch':torch.__version__,'cuda':torch.version.cuda,'gpu':torch.cuda.get_device_name(0),'seed':6910,
        'weights':'RANDOM_NOT_PRETRAINED','images_scored':0,'human_labels':0,
        'deterministic_controls':a.deterministic,
        'worker_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'helper_sha256':{v:doc['clip_benchmark_versions'][v]['source_sha256'] for v in helpers},
        'original_interleaved_classifier_compare':compare(c['1.4.0'],c['1.6.2']),
        'original_interleaved_logits_compare':compare(first['1.4.0'],first['1.6.2']),
        'same_helper_repeated_classifiers':{v:compare(c[v],repeat_c[v]) for v in helpers},
        'same_helper_repeated_own_logits':{'1.4.0':compare(own[0][1],own[2][1]),'1.6.2':compare(own[1][1],own[3][1])},
        'cross_helper_own_logits_after_warmup':compare(own[0][1],own[1][1]),
        'cross_helper_shared_classifier_logits':compare(shared[0][1],shared[1][1]),
        'initial_vs_later_own_logits':{v:compare(first[v],own[i][1]) for i,v in enumerate(helpers)},
        'fp32_classifier_compare':compare(full_c['1.4.0'],full_c['1.6.2']),
        'fp32_logits_compare':compare(full_p['1.4.0'],full_p['1.6.2']),
        'original_logits':{v:first[v].tolist() for v in helpers},
        'flags':{'matmul_tf32':torch.backends.cuda.matmul.allow_tf32,'cudnn_tf32':torch.backends.cudnn.allow_tf32,
                 'cudnn_benchmark':torch.backends.cudnn.benchmark,'cudnn_deterministic':torch.backends.cudnn.deterministic,
                 'cublas_workspace_config':os.environ.get('CUBLAS_WORKSPACE_CONFIG')}}
    with (a.output/'result.json').open('x') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps(result),flush=True)

if __name__=='__main__':main()
