"""Four fixed development images, native SenseNova understanding, retained logits."""
import argparse
import hashlib
import json
import sys
import time
from pathlib import Path

from sensenova_native_prompt import render

MODEL = 'sensenova/SenseNova-U1.5-8B-MoT'
REVISION = '9feeeab8a2792514d109cd34589342a2cc1d4ab2'
COHORT_SHA = '9cdab71778e39f4b916b74f239528ba3dd0d6d258c979dce3cce7f874b728263'
TOKEN_FILES = ['added_tokens.json', 'merges.txt', 'special_tokens_map.json', 'tokenizer_config.json', 'vocab.json']


def json_ready(value):
    if isinstance(value, dict): return {key:json_ready(item) for key,item in value.items()}
    if isinstance(value, (set, frozenset)): return [json_ready(item) for item in sorted(value)]
    if isinstance(value, (tuple, list)): return [json_ready(item) for item in value]
    if value is None or isinstance(value, (str,int,float,bool)): return value
    raise TypeError('unsupported loading diagnostic type: '+type(value).__name__)


def sha(path):
    digest = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b''):
            digest.update(chunk)
    return digest.hexdigest()


def prepare(source, cohort_path, image_root):
    freeze_path = Path('research/artifacts/sensenova_inference_source_2026-10-04.json')
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    files = {p.relative_to(source).as_posix(): sha(p) for p in (source / 'sensenova_u1').rglob('*.py')}
    if files != freeze['files_sha256'] or freeze['model'] != MODEL or freeze['revision'] != REVISION:
        raise ValueError('native source freeze mismatch')
    if sha(cohort_path) != COHORT_SHA:
        raise ValueError('development cohort mismatch')
    samples = json.loads(cohort_path.read_text(encoding='utf-8'))['samples'][:4]
    if len(samples) != 4 or len({row['sample_id'] for row in samples}) != 4:
        raise ValueError('fixed four-image identity mismatch')
    for row in samples:
        path = Path(row['img_path'].replace('\\', '/'))
        if path.is_absolute() or '..' in path.parts or sha(image_root / path) != row['image_sha256']:
            raise ValueError('image provenance mismatch')
    return samples, freeze_path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    cohort_path = Path('research/artifacts/resource_control_development_cohort_2026-10-04.json')
    image_root = Path('data/evalmuse_replacement_400/images')
    samples, freeze_path = prepare(args.source, cohort_path, image_root)
    args.output.mkdir(parents=True, exist_ok=False)
    receipt = dict(model=MODEL, revision=REVISION, sample_ids=[r['sample_id'] for r in samples],
                   cohort_sha256=COHORT_SHA, source_freeze_sha256=sha(freeze_path),
                   runner_sha256=sha(Path(__file__)), helper_sha256=sha('scripts/sensenova_native_prompt.py'),
                   human_labels_read=False, calibration_applied=False, semantic_quality_certified=False,
                   max_new_tokens=8, min_pixels=512*512, max_pixels=1024*1024,
                   processing_scope='native algorithm with bounded canary pixel cap; not resolution matched',
                   reference_environment_claimed=False)
    (args.output / 'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    from huggingface_hub import snapshot_download
    import numpy as np
    import torch
    import transformers
    from transformers import AutoTokenizer
    from PIL import Image
    sys.path.insert(0, str(args.source.resolve()))
    from sensenova_u1 import NEOChatModel
    from sensenova_u1.models.neo_unify.conversation import get_conv_template
    from sensenova_u1.models.neo_unify.utils import load_image_native
    started = time.perf_counter()
    try:
        snapshot = Path(snapshot_download(repo_id=MODEL, revision=REVISION, max_workers=2,
                         allow_patterns=TOKEN_FILES + ['config.json', 'generation_config.json',
                                                       'model.safetensors.index.json', '*.safetensors']))
        if sha(snapshot / 'config.json') != '6497591f64cb0dd6917fbb10c0cd13024e5817179a9aa3700998eb137a553d6b':
            raise ValueError('fixed model config mismatch')
        if sha(snapshot / 'model.safetensors.index.json') != '14bd9eda56dc3d520fe6127bf158b2eed292d3a7ac73667586390eb8e03491b9':
            raise ValueError('fixed tensor index mismatch')
        index = json.loads((snapshot / 'model.safetensors.index.json').read_text())
        shards = sorted(set(index['weight_map'].values()))
        if any(Path(name).name != name or not name.endswith('.safetensors') for name in shards):
            raise ValueError('unsafe tensor shard path')
        weight_files = {name: dict(bytes=(snapshot/name).stat().st_size, sha256=sha(snapshot/name)) for name in shards}
        download_report = dict(status='success', acquisition_seconds=time.perf_counter()-started,
                               tensor_bytes=index['metadata']['total_size'], weight_files=weight_files)
    except Exception as error:
        (args.output/'download.json').write_text(json.dumps(dict(status='failure', error=repr(error),
                acquisition_seconds=time.perf_counter()-started), indent=2), encoding='utf-8')
        raise
    (args.output/'download.json').write_text(json.dumps(download_report, indent=2), encoding='utf-8')
    started = time.perf_counter()
    try:
        tokenizer = AutoTokenizer.from_pretrained(snapshot, local_files_only=True, trust_remote_code=False)
        expected = {'<IMG_CONTEXT>':151669, '<img>':151670, '</img>':151671, '<|im_end|>':151645}
        if any(tokenizer.encode(text, add_special_tokens=False) != [identity] for text, identity in expected.items()):
            raise ValueError('native tokenizer gate mismatch')
        encoded = {text:tokenizer.encode(text,add_special_tokens=False)
                   for text in ('Yes','yes',' Yes',' yes','No','no',' No',' no')}
        if any(len(ids)!=1 for ids in encoded.values()):raise ValueError('binary variant is not single-token')
        yes = sorted({ids[0] for text,ids in encoded.items() if text.strip().lower()=='yes'})
        no = sorted({ids[0] for text,ids in encoded.items() if text.strip().lower()=='no'})
        if yes != [7414,9454,9693,9834] or no != [902,2152,2308,2753]:
            raise ValueError('fixed binary token sets mismatch')
        model, loading = NEOChatModel.from_pretrained(snapshot, dtype=torch.bfloat16, device_map='cuda:0',
                    use_safetensors=True, local_files_only=True, output_loading_info=True)
        model.eval()
        if any(loading.get(key) for key in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs')):
            raise ValueError('weight loading not exact: '+repr(loading))
        model.img_context_token_id = 151669
        model.img_start_token_id = 151670
        if model.language_model.config._attn_implementation != 'eager':
            raise ValueError('native understanding eager backend required')
        torch.cuda.synchronize()
        load = dict(status='success', load_seconds=time.perf_counter()-started, loading_info=json_ready(loading),
                    torch=torch.__version__, transformers=transformers.__version__, gpu=torch.cuda.get_device_name(0),
                    yes_ids=yes, no_ids=no, template=model.template, system_message=model.system_message)
    except Exception as error:
        (args.output/'load.json').write_text(json.dumps(dict(status='failure',error=repr(error),
                load_seconds=time.perf_counter()-started),indent=2),encoding='utf-8')
        raise
    (args.output/'load.json').write_text(json.dumps(load,indent=2),encoding='utf-8')
    torch.manual_seed(6910)
    with (args.output/'results.jsonl').open('x',encoding='utf-8') as handle:
        for row in samples:
            started = time.perf_counter()
            result = dict(sample_id=row['sample_id'], image_sha256=row['image_sha256'])
            try:
                with Image.open(image_root/row['img_path']) as image:
                    pixels, grid = load_image_native(image.convert('RGB'), model.patch_size, model.downsample_ratio,
                                         min_pixels=512*512,max_pixels=1024*1024,upscale=False)
                text = 'Does this image accurately match the following description? Answer only Yes or No. Description: '+row['prompt']
                formatted = render(get_conv_template(model.template),text,grid.tolist(),model.downsample_ratio,model.system_message)
                inputs = tokenizer(formatted['query'],return_tensors='pt').to(model.device)
                pixels, grid = pixels.to(model.device,dtype=torch.bfloat16), grid.to(model.device)
                if int((inputs['input_ids']==151669).sum()) != formatted['image_context_tokens']:
                    raise ValueError('native image token count mismatch')
                torch.cuda.synchronize()
                preprocessing = time.perf_counter()-started
                torch.cuda.reset_peak_memory_stats()
                generation_started = time.perf_counter()
                with torch.inference_mode():
                    generated = model.generate(pixel_values=pixels,grid_hw=grid,**inputs,max_new_tokens=8,
                              do_sample=False,eos_token_id=151645,return_dict_in_generate=True,output_scores=True)
                torch.cuda.synchronize()
                count = len(generated.scores)
                if not 1 <= count <= 8 or generated.sequences.shape[-1] < count:
                    raise ValueError('native generation output shape mismatch')
                logits = generated.scores[0][0].float()
                probs = torch.softmax(logits,dim=-1)
                yp, np_ = probs[yes].sum().item(), probs[no].sum().item()
                result.update(status='success',answer=tokenizer.decode(generated.sequences[0,-count:],skip_special_tokens=True),
                    yes_probability=yp,no_probability=np_,yes_no_mass=yp+np_,normalized_yes=yp/(yp+np_) if yp+np_>0 else None,
                    input_tokens=int(inputs['input_ids'].shape[-1]),output_tokens=count,grid=grid.tolist(),
                    image_context_tokens=formatted['image_context_tokens'],preprocessing_seconds=preprocessing,
                    inference_seconds=time.perf_counter()-generation_started,peak_memory_bytes=torch.cuda.max_memory_allocated(),
                    logits_file=row['sample_id']+'.npz')
                np.savez_compressed(args.output/result['logits_file'],first_token_logits=logits.cpu().numpy())
            except Exception as error:
                result.update(status='failure',error=repr(error))
            result['attempt_seconds'] = time.perf_counter()-started
            handle.write(json.dumps(result)+'\n');handle.flush()
            print(json.dumps(result),flush=True)
            if result['status']=='failure':
                raise RuntimeError('bounded canary failed; preserve completed attempts before any expansion')


if __name__ == '__main__':
    main()
