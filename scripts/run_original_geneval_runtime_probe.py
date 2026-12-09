"""GPU compatibility probe on synthetic tensors, not pretrained judge validation.

May install packages ONLY with --install in a fresh Slurm probe venv. Does not
download detector/CLIP weights or produce image evaluation scores/human labels.
"""
import argparse
import hashlib
import importlib.metadata
import importlib.util
import json
from pathlib import Path
import subprocess
import sys


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_json(path, value):
    with path.open('x', encoding='utf-8') as stream:
        json.dump(value, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write('\n')


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def immutable_wheel_urls(probe):
    result = []
    for name in ('torch','torchvision'):
        row = probe['wheel_targets'][name]
        if not row['url'].startswith(('https://download.pytorch.org/','https://download-r2.pytorch.org/')):
            raise ValueError('unapproved Torch wheel host')
        if len(row['sha256']) != 64 or any(c not in '0123456789abcdef' for c in row['sha256']):
            raise ValueError('content-addressed wheel required')
        result.append(row['url']+'#sha256='+row['sha256'])
    return result


def install(probe, requirements, output):
    # Installation cannot accidentally modify an existing inference environment.
    prefix = Path(sys.prefix).resolve()
    if (not prefix.name.startswith('original-geneval-probe-')
            or prefix.parent != Path('Temp/envs').resolve()):
        raise ValueError('fresh project envs/original-geneval-probe-JOBID venv required')
    base = [sys.executable,'-m','pip','install','--disable-pip-version-check','--timeout','45','--retries','2']
    subprocess.run(base+['--no-deps','--report',str(output/'torch-install-report.json'),*immutable_wheel_urls(probe)],check=True)
    subprocess.run(base+['--index-url','https://pypi.org/simple','--report',str(output/'deps-install-report.json'),'-r',str(requirements)],check=True)
    cv = subprocess.run([sys.executable,'-c','import cv2; print(cv2.__version__)'],text=True,capture_output=True)
    write_json(output/'opencv-import-initial.json',{'returncode':cv.returncode,'stdout':cv.stdout,'stderr':cv.stderr})
    if cv.returncode:
        if 'libGL.so' not in cv.stderr:
            raise RuntimeError('unexpected OpenCV import failure; see receipt')
        # Explicit portability workaround confined to this fresh environment.
        subprocess.run(base+['--index-url','https://pypi.org/simple','--report',str(output/'headless-install-report.json'),
                             'opencv-python-headless==4.7.0.72'],check=True)
    installed = subprocess.run([sys.executable,'-m','pip','freeze','--all'],text=True,capture_output=True,check=True)
    with (output/'pip-freeze.txt').open('x',encoding='utf-8') as stream:
        stream.write(installed.stdout)
    check = subprocess.run([sys.executable,'-m','pip','check'],text=True,capture_output=True)
    write_json(output/'pip-check.json',{'returncode':check.returncode,'stdout':check.stdout,'stderr':check.stderr})
    # A pre-existing base image conflict must stay visible, not be called clean.
    return {'opencv_headless_fallback':cv.returncode != 0,'pip_check_passed':check.returncode == 0}


def gpu_checks(source_dir, probe, upstream):
    import torch
    import torchvision
    import mmcv
    import mmdet
    import cv2
    import open_clip
    from clip_benchmark.metrics import zeroshot_classification as installed_color_helper
    from mmcv.ops import nms, roi_align
    from mmcv.ops.multi_scale_deform_attn import MultiScaleDeformableAttnFunction, multi_scale_deformable_attn_pytorch
    if torch.__version__ != '2.0.1+cu118' or torchvision.__version__ != '0.15.2+cu118' or torch.version.cuda != '11.8':
        raise ValueError('unexpected Torch/vision/CUDA port runtime')
    if not torch.cuda.is_available():
        raise RuntimeError('allocated GPU required; no CPU fallback')
    torch.manual_seed(6910)
    torch.cuda.manual_seed_all(6910)
    boxes=torch.tensor([[0.,0.,10.,10.],[1.,1.,9.,9.],[20.,20.,30.,30.]],device='cuda')
    scores=torch.tensor([.9,.8,.7],device='cuda')
    _,indices=nms(boxes,scores,.5)
    if indices.tolist()!=[0,2]: raise ValueError('CUDA NMS mismatch')
    image=torch.arange(16,dtype=torch.float32,device='cuda').reshape(1,1,4,4)
    rois=torch.tensor([[0.,0.,0.,3.,3.]],device='cuda')
    result=roi_align(image,rois,(2,2),1.,2,'avg',True)
    reference=torchvision.ops.roi_align(image,rois,(2,2),1.,2,True)
    torch.testing.assert_close(result,reference,rtol=1e-5,atol=1e-6)
    value=torch.arange(8,dtype=torch.float32,device='cuda').reshape(1,4,1,2)
    shapes=torch.tensor([[2,2]],device='cuda',dtype=torch.long)
    offsets=torch.tensor([0],device='cuda',dtype=torch.long)
    locations=torch.tensor([.25,.25,.75,.75,.25,.75,.75,.25],device='cuda').reshape(1,2,1,1,2,2)
    weights=torch.full((1,2,1,1,2),.5,device='cuda')
    with torch.no_grad():
        deform=MultiScaleDeformableAttnFunction.apply(value,shapes,offsets,locations,weights,64)
        cpu=multi_scale_deformable_attn_pytorch(value.cpu(),shapes.cpu(),locations.cpu(),weights.cpu())
    torch.testing.assert_close(deform.cpu(),cpu,rtol=1e-5,atol=1e-6)
    # Import the unchanged upstream evaluator, but do not call load_models/main.
    module=load_module(upstream,'geneval_original_import_probe')
    imported=module.DEVICE=='cuda' and hasattr(module,'evaluate')
    candidates=[Path(mmdet.__file__).parent/'.mim/configs',Path(mmdet.__file__).parent.parent/'configs']
    suffix=Path('mask2former/mask2former_swin-s-p4-w7-224_lsj_8x2_50e_coco.py')
    config=next((base/suffix for base in candidates if (base/suffix).is_file()),None)
    if config is None: raise ValueError('Mask2Former configuration not present in installed package')
    parsed=mmcv.Config.fromfile(str(config))
    if parsed.model.type!='Mask2Former': raise ValueError('unexpected detector configuration')
    helpers={}
    if sha(Path(installed_color_helper.__file__)) != probe['clip_benchmark_versions']['1.6.2']['source_sha256']:
        raise ValueError('installed color helper differs from audited candidate wheel')
    for version in ('1.4.0','1.6.2'):
        path=source_dir/('zeroshot_classification-'+version+'.py')
        if sha(path)!=probe['clip_benchmark_versions'][version]['source_sha256']:
            raise ValueError('color helper source hash mismatch')
        helper=load_module(path,'color_helper_'+version.replace('.','_'))
        helper.tqdm=lambda values,*a,**kw:values
        helpers[version]=helper
    # True ViT-L-14 architecture, RANDOM weights: this is not a color-accuracy test.
    model,_,_=open_clip.create_model_and_transforms('ViT-L-14',pretrained=None,device='cuda')
    model.eval()
    tokenizer=open_clip.get_tokenizer('ViT-L-14')
    classes=['red','orange','yellow','green','blue','purple','pink','brown','black','white']
    templates=['a photo of a {c} car','a photo of a {c}-colored car','a photo of a {c} object']
    test_images=torch.randn(2,3,224,224)
    classifiers, predictions={},{}
    with torch.inference_mode():
        for version,helper in helpers.items():
            classifiers[version]=helper.zero_shot_classifier(model,tokenizer,classes,templates,'cuda')
            loader=torch.utils.data.DataLoader(torch.utils.data.TensorDataset(test_images,torch.tensor([0,1])),batch_size=2)
            predictions[version],_=helper.run_classification(model,classifiers[version],loader,'cuda')
    torch.testing.assert_close(classifiers['1.4.0'],classifiers['1.6.2'],rtol=1e-5,atol=1e-6)
    torch.testing.assert_close(predictions['1.4.0'],predictions['1.6.2'],rtol=1e-5,atol=1e-6)
    if not torch.equal(predictions['1.4.0'].argmax(1),predictions['1.6.2'].argmax(1)):
        raise ValueError('color helper argmax discrepancy')
    return {'scope':'synthetic_kernel_and_random_weight_color_helper_probe_not_pretrained_validation',
            'torch':torch.__version__,'torchvision':torchvision.__version__,'cuda':torch.version.cuda,
            'gpu':torch.cuda.get_device_name(0),'capability':list(torch.cuda.get_device_capability(0)),
            'mmcv':mmcv.__version__,'mmdet':mmdet.__version__,'opencv':cv2.__version__,
            'clip_benchmark':importlib.metadata.version('clip-benchmark'),
            'upstream_imported':imported,'upstream_source_sha256':sha(upstream),
            'detector_config':str(config),'detector_config_sha256':sha(config),
            'cuda_nms_indices':indices.tolist(),'roi_align_matches_torchvision':True,'deformable_attention_matches_CPU':True,
            'color_classifier_max_abs_delta':float((classifiers['1.4.0']-classifiers['1.6.2']).abs().max()),
            'color_predictions_max_abs_delta':float((predictions['1.4.0']-predictions['1.6.2']).abs().max()),
            'color_argmax_identical':True,'CLIP_weights':'RANDOM_NOT_PRETRAINED','images_scored':0,'human_labels':0,
            'pretrained_detector_and_color_validation_required':True}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ('probe','requirements','upstream','output'):
        parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--install',action='store_true')
    args=parser.parse_args()
    args.output.mkdir(parents=True,exist_ok=False)
    document=json.loads(args.probe.read_text(encoding='utf-8'))
    provenance={'probe_sha256':sha(args.probe),'worker_sha256':sha(Path(__file__)),
                'requirements_sha256':sha(args.requirements),'upstream_source_sha256':sha(args.upstream)}
    write_json(args.output/'inputs.json',provenance)
    try:
        installation=install(document,args.requirements,args.output) if args.install else {'installation':'not_requested'}
        result=gpu_checks(args.probe.parent,document,args.upstream)
        write_json(args.output/'result.json',{'passed':True,**provenance,**installation,**result})
        print(json.dumps(result,ensure_ascii=False),flush=True)
    except Exception as exc:
        write_json(args.output/'failure.json',{'kind':'compatibility_probe_failure_not_experiment_score',
                   **provenance,'exception':type(exc).__name__,'message':str(exc)})
        raise


if __name__=='__main__':
    main()
