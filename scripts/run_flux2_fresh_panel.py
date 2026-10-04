"""Generate every frozen panel/seed pair; keep identity, cost and image hashes."""
import argparse
import hashlib
import json
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--panel',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    digest = hashlib.sha256(args.panel.read_bytes()).hexdigest()
    if digest!='6e82362c4da281091f07e498c0e5035e4734931222084df858f0cdb2b3ff0349':
        raise ValueError('frozen panel mismatch')
    panel = json.loads(args.panel.read_text(encoding='utf-8'))
    if len(panel['prompts'])!=12 or panel['seeds']!=[6910,6911]: raise ValueError('panel grid mismatch')
    args.output.mkdir(parents=True,exist_ok=False)
    import torch, diffusers, transformers
    from diffusers import Flux2KleinPipeline
    definition = panel['models']['flux2']
    receipt = dict(**definition,panel_sha256=digest,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        torch=torch.__version__,diffusers=diffusers.__version__,transformers=transformers.__version__,
        gpu=torch.cuda.get_device_name(0),human_labels_available=False,prompt_rewriting=False,
        expected_images=24)
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    started = time.perf_counter()
    pipe = Flux2KleinPipeline.from_pretrained(definition['model'],revision=definition['revision'],
                                            torch_dtype=torch.bfloat16).to('cuda')
    torch.cuda.synchronize()
    (args.output/'load.json').write_text(json.dumps(dict(load_seconds=time.perf_counter()-started)),encoding='utf-8')
    with (args.output/'results.jsonl').open('x',encoding='utf-8') as handle:
        for prompt in panel['prompts']:
            for seed in panel['seeds']:
                torch.cuda.reset_peak_memory_stats()
                started = time.perf_counter()
                row = dict(**prompt,seed=seed)
                try:
                    image = pipe(prompt=prompt['prompt'],height=1024,width=1024,guidance_scale=1.,
                        num_inference_steps=4,generator=torch.Generator(device='cuda').manual_seed(seed)).images[0]
                    torch.cuda.synchronize()
                    path = args.output/f"{prompt['prompt_id']}-{seed}.png"
                    if path.exists(): raise FileExistsError(path)
                    image.save(path)
                    row.update(success=True,image_file=path.name,image_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                               image_size=list(image.size))
                except Exception as error:
                    row.update(success=False,error=repr(error))
                row.update(attempt_seconds=time.perf_counter()-started,peak_memory_bytes=torch.cuda.max_memory_allocated())
                handle.write(json.dumps(row)+'\n'); handle.flush()
                print(json.dumps(row),flush=True)
                if not row['success'] and any(x in row['error'].lower() for x in ('out of memory','device-side assert','illegal memory')):
                    raise RuntimeError('fatal GPU failure; previous outputs retained')


if __name__ == '__main__': main()
