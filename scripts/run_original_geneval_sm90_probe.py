"""Build unchanged MMCV 1.7.2 for sm90 and run the prior synthetic compatibility checks.

No pretrained weights, image scoring, human labels or judge threshold changes.
"""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path,PurePosixPath
import subprocess
import sys
import tarfile

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):
    with Path(path).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,allow_nan=False)

def extract_source(archive,destination,expected_sha,commit):
    if sha(archive)!=expected_sha:raise ValueError('MMCV source archive checksum mismatch')
    destination=Path(destination);destination.mkdir(exist_ok=False)
    root='mmcv-'+commit
    with tarfile.open(archive,'r:gz') as tar:
        for member in tar.getmembers():
            p=PurePosixPath(member.name)
            if p.is_absolute() or '\\' in member.name or '..' in p.parts or not p.parts or p.parts[0]!=root:
                raise ValueError('unsafe or unexpected source archive path')
            if member.issym():
                # v1.7.2 ships this dangling documentation-only logo link; do not create it.
                if member.name==root+'/docs/zh_cn/mmcv-logo.png' and member.linkname=='../docs/mmcv-logo.png':continue
                raise ValueError('source links and special files rejected')
            elif not (member.isfile() or member.isdir()):raise ValueError('source links and special files rejected')
        tar.extractall(destination,members=[m for m in tar.getmembers() if not m.issym()])
    return destination/root

def command(argv,log,env=None):
    with Path(log).open('x',encoding='utf-8') as f:
        subprocess.run([str(a) for a in argv],stdout=f,stderr=subprocess.STDOUT,check=True,env=env)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--stage',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('project Temp output required')
    a.output.mkdir(parents=True,exist_ok=False)
    stage=a.stage;out=a.output
    prefix=Path(sys.prefix).resolve()
    if prefix.parent!=Path('Temp/envs').resolve() or not prefix.name.startswith('original-geneval-probe-'):
        raise ValueError('fresh project probe venv required')
    freeze=json.loads((stage/'build-freeze.json').read_text())
    spec=importlib.util.spec_from_file_location('prior_runtime',stage/'scripts/run_original_geneval_runtime_probe.py')
    prior=importlib.util.module_from_spec(spec);spec.loader.exec_module(prior)
    provenance={'scope':'source_built_sm90_synthetic_compatibility_not_pretrained_validation',
                'worker_sha256':sha(__file__),'prior_worker_sha256':sha(stage/'scripts/run_original_geneval_runtime_probe.py'),
                'build_freeze_sha256':sha(stage/'build-freeze.json'),'requirements_sha256':sha(stage/'requirements-sm90.txt'),
                'mmcv_commit':freeze['mmcv_commit'],'mmcv_source_sha256':freeze['mmcv_source_sha256'],
                'requested_build_base_digest':freeze['digest'],'architecture_target':'9.0','images_scored':0,'human_labels':0}
    provenance['source_doc_links_omitted']=['docs/zh_cn/mmcv-logo.png (upstream dangling link)']
    write(out/'inputs.json',provenance)
    phase='dependency_install'
    try:
        print(json.dumps({'stage':phase}),flush=True)
        document=json.loads((stage/'protocol/probe.json').read_text())
        installation=prior.install(document,stage/'requirements-sm90.txt',out)
        phase='compiler_and_torch_precheck'
        import torch
        assert torch.__version__=='2.0.1+cu118' and torch.version.cuda=='11.8'
        assert torch.cuda.is_available()
        nvcc=subprocess.run(['nvcc','--version'],text=True,capture_output=True,check=True).stdout
        assert 'release 11.8' in nvcc
        assert (torch.ones(1,device='cuda')+1).item()==2
        write(out/'torch-cuda-precheck.json',{'passed':True,'torch':torch.__version__,'cuda':torch.version.cuda,
              'gpu':torch.cuda.get_device_name(0),'capability':list(torch.cuda.get_device_capability(0)),'nvcc':nvcc})
        baseline=Path('Temp/envs/original-geneval-probe-758276/lib/python3.10/site-packages/mmcv')
        extensions=list(baseline.glob('_ext*.so'))
        if len(extensions)==1:
            write(out/'prebuilt-extension-identity.json',{'path':str(extensions[0]),'sha256':sha(extensions[0])})
            command(['cuobjdump','--list-elf',extensions[0]],out/'prebuilt-elf-architectures.txt')
            command(['cuobjdump','--list-ptx',extensions[0]],out/'prebuilt-ptx-architectures.txt')
        phase='mmcv_source_build'
        print(json.dumps({'stage':phase,'arch':'9.0'}),flush=True)
        source=extract_source(stage/'mmcv-1.7.2-source.tar.gz',out/'source',freeze['mmcv_source_sha256'],freeze['mmcv_commit'])
        env=dict(os.environ,MMCV_WITH_OPS='1',FORCE_CUDA='1',TORCH_CUDA_ARCH_LIST='9.0',MAX_JOBS='8')
        wheelhouse=out/'wheels';wheelhouse.mkdir()
        command([sys.executable,'-m','pip','wheel','--no-deps','--no-build-isolation','--wheel-dir',wheelhouse,source],out/'mmcv-build.log',env)
        wheels=list(wheelhouse.glob('mmcv_full-1.7.2-*.whl'));assert len(wheels)==1
        write(out/'built-wheel.json',{'file':str(wheels[0]),'sha256':sha(wheels[0]),'bytes':wheels[0].stat().st_size,
                                    'source_commit':freeze['mmcv_commit'],'architecture_target':'9.0'})
        phase='built_wheel_install'
        command([sys.executable,'-m','pip','install','--no-deps','--report',out/'built-wheel-install-report.json',wheels[0]],out/'built-wheel-install.log')
        import mmcv
        extension=list(Path(mmcv.__file__).parent.glob('_ext*.so'));assert len(extension)==1
        command(['cuobjdump','--list-elf',extension[0]],out/'built-elf-architectures.txt')
        assert 'sm_90' in (out/'built-elf-architectures.txt').read_text()
        phase='prior_gpu_checks'
        print(json.dumps({'stage':phase}),flush=True)
        result=prior.gpu_checks(stage/'protocol',document,stage/'upstream/evaluate_images.py')
        command([sys.executable,'-m','pip','freeze','--all'],out/'pip-freeze-final.txt')
        checked=subprocess.run([sys.executable,'-m','pip','check'],text=True,capture_output=True)
        write(out/'pip-check-final.json',{'returncode':checked.returncode,'stdout':checked.stdout,'stderr':checked.stderr})
        installation['pip_check_before_source_build_passed']=installation.pop('pip_check_passed')
        report={**provenance,**installation,**result,'passed':True,'pip_check_passed':checked.returncode==0,
                'mmcv_build':'upstream_1.7.2_source_sm90','built_wheel_sha256':sha(wheels[0])}
        write(out/'result.json',report);print(json.dumps(report),flush=True)
    except Exception as error:
        write(out/'failure.json',{**provenance,'phase':phase,'exception':type(error).__name__,'message':str(error)})
        raise

if __name__=='__main__':main()
