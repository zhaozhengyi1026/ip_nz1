"""Run every frozen Ming prompt/seed only after successful compatibility canary."""
import argparse
import hashlib
import json
import os
import time
from pathlib import Path
from types import SimpleNamespace


def main():
    parser = argparse.ArgumentParser()
    for name in ('panel','canary','output'): parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    compatibility = json.loads((args.canary/'compatibility.json').read_text())
    if len(compatibility['checks'])!=4 or not all(c['exact_match'] for c in compatibility['checks']):
        raise ValueError('numeric gate unavailable')
    if compatibility['state']['calls']<=4 or not (args.canary/'image.png').is_file():
        raise ValueError('successful full generation required')
    timing = json.loads((args.canary/'timing.json').read_text())
    if hashlib.sha256((args.canary/'image.png').read_bytes()).hexdigest()!=timing['image_sha256']:
        raise ValueError('canary image mismatch')
    digest = hashlib.sha256(args.panel.read_bytes()).hexdigest()
    if digest!='6e82362c4da281091f07e498c0e5035e4734931222084df858f0cdb2b3ff0349':
        raise ValueError('panel mismatch')
    panel = json.loads(args.panel.read_text())
    args.output.mkdir(parents=True,exist_ok=False)
    import torch
    import infer
    from inference_profile import resolve_model_directory,load_checkpoint_capabilities
    from ming_sdpa_compat import install
    state = install()
    definition = panel['models']['ming']
    canary_receipt = json.loads((args.canary/'receipt.json').read_text())
    if any(canary_receipt[key]!=definition[key] for key in ('model','revision')):
        raise ValueError('canary model identity mismatch')
    receipt = dict(**definition,panel_sha256=digest,prompt_rewriting=False,human_labels_available=False,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),expected_images=24,
        canary_timing_sha256=hashlib.sha256((args.canary/'timing.json').read_bytes()).hexdigest(),
        process_local_sdpa_compatibility=True)
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2))
    started = time.perf_counter()
    directory = resolve_model_directory(definition['model'],revision=definition['revision'],cache_dir=os.environ['HF_HOME'])
    profile = load_checkpoint_capabilities(directory)
    profile.validate_task('text-to-image',has_reference_image=False,num_layers=1)
    config = SimpleNamespace(processor=None,dtype='bfloat16',attn_implementation='eager',
        device='cuda:0',device_map='balanced',num_gpus=1)
    model,processor = infer.load_model_and_processor(directory,config)
    torch.cuda.synchronize()
    (args.output/'load.json').write_text(json.dumps(dict(load_seconds=time.perf_counter()-started)))
    with (args.output/'results.jsonl').open('x') as handle:
        for prompt in panel['prompts']:
            for seed in panel['seeds']:
                row = dict(**prompt,seed=seed)
                torch.cuda.reset_peak_memory_stats()
                started = time.perf_counter()
                try:
                    images = infer.run_generation(model,processor,profile,task='text-to-image',
                        prompt=prompt['prompt'],input_image=None,resolution=1024,
                        sampling=profile.resolve_sampling_parameters(steps=12,cfg=1.),
                        seed=seed,num_layers=1,dtype=torch.bfloat16)
                    torch.cuda.synchronize()
                    if len(images)!=1 or images[0].size!=(1024,1024): raise ValueError('unexpected output')
                    path = args.output/f"{prompt['prompt_id']}-{seed}.png"
                    if path.exists(): raise FileExistsError(path)
                    images[0].save(path)
                    row.update(success=True,image_file=path.name,image_size=list(images[0].size),
                               image_sha256=hashlib.sha256(path.read_bytes()).hexdigest())
                except Exception as error: row.update(success=False,error=repr(error))
                row.update(attempt_seconds=time.perf_counter()-started,peak_memory_bytes=torch.cuda.max_memory_allocated())
                handle.write(json.dumps(row)+'\n');handle.flush()
                print(json.dumps(row),flush=True)
                if not row['success']: raise RuntimeError('canary expansion failure; outputs retained, no silent retries')
    (args.output/'compatibility.json').write_text(json.dumps(state,indent=2))


if __name__ == '__main__': main()
