"""Offline container probe: import/config/preprocessing/small tensors, no weights."""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--config',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    freeze_path=Path('research/artifacts/sensenova_inference_source_2026-10-04.json')
    freeze=json.loads(freeze_path.read_text(encoding='utf-8'))
    files={p.relative_to(args.source).as_posix():hashlib.sha256(p.read_bytes()).hexdigest()
           for p in (args.source/'sensenova_u1').rglob('*.py')}
    if files!=freeze['files_sha256']:raise ValueError('inference source subset mismatch')
    if hashlib.sha256(args.config.read_bytes()).hexdigest()!='6497591f64cb0dd6917fbb10c0cd13024e5817179a9aa3700998eb137a553d6b':
        raise ValueError('fixed config mismatch')
    args.output.mkdir(parents=True,exist_ok=False)
    receipt=dict(source_freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
        script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        weights_downloaded=False,model_instantiated=False,human_labels_read=False,
        source_files_verified=len(files),reference_environment_claimed=False)
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['TRANSFORMERS_OFFLINE']='1'
    import torch,transformers,torchvision
    from PIL import Image
    def blocked(*args,**kwargs):raise RuntimeError('weight IO forbidden in import-only probe')
    torch.load=blocked
    torch.save=blocked
    sys.path.insert(0,str(args.source.resolve()))
    started=time.perf_counter()
    import sensenova_u1
    from sensenova_u1.models.neo_unify.modeling_qwen3 import _sdpa_attn_func
    from sensenova_u1.models.neo_unify.utils import load_image_native
    config=sensenova_u1.NEOChatConfig(**json.loads(args.config.read_text(encoding='utf-8')))
    if config.model_type!='neo_chat' or config.llm_config.num_hidden_layers!=42:
        raise ValueError('native config parsing mismatch')
    pixels,grid=load_image_native(Image.new('RGB',(256,256),(120,90,60)),
        patch_size=config.patch_size,downsample_ratio=config.downsample_ratio,min_pixels=65536,max_pixels=65536)
    if list(pixels.shape)!=[256,768] or grid.tolist()!=[[16,16]] or not torch.isfinite(pixels).all():
        raise ValueError('native preprocessing mismatch')
    if not torch.cuda.is_available():raise ValueError('allocated CUDA device required for numerical gate')
    torch.manual_seed(6910)
    checks=[]
    for dtype in (torch.float32,torch.bfloat16):
        for causal in (False,True):
            q=torch.randn(1,16,4,16,device='cuda',dtype=dtype)
            k=torch.randn(1,16,2,16,device='cuda',dtype=dtype)
            v=torch.randn(1,16,2,16,device='cuda',dtype=dtype)
            actual=_sdpa_attn_func(q,k,v,causal=causal)
            qh=q.transpose(1,2).float()
            kh=k.transpose(1,2).repeat_interleave(2,dim=1).float()
            vh=v.transpose(1,2).repeat_interleave(2,dim=1).float()
            logits=qh@kh.transpose(-1,-2)/4
            if causal:logits=logits.masked_fill(torch.ones(16,16,device='cuda',dtype=torch.bool).triu(1),float('-inf'))
            expected=(torch.softmax(logits,dim=-1)@vh).transpose(1,2)
            tolerance=3e-2 if dtype==torch.bfloat16 else 1e-5
            torch.testing.assert_close(actual.float(),expected,atol=tolerance,rtol=tolerance)
            checks.append(dict(dtype=str(dtype),causal=causal,max_absolute_error=float((actual.float()-expected).abs().max())))
    report=dict(import_and_config_success=True,native_preprocessing_success=True,numerical_checks=checks,
        elapsed_seconds=time.perf_counter()-started,torch=torch.__version__,transformers=transformers.__version__,
        torchvision=torchvision.__version__,gpu=torch.cuda.get_device_name(0),
        peak_allocated_memory_bytes=torch.cuda.max_memory_allocated(),
        weights_downloaded=False,model_instantiated=False,understanding_generation_verified=False,
        unequal_query_key_causal_alignment_verified=False)
    (args.output/'probe.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report),flush=True)


if __name__=='__main__':main()
