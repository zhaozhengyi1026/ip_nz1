"""One pinned T2I generation, not a labeled evaluator benchmark."""
import argparse
import hashlib
import json
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    import torch
    import diffusers
    import transformers
    from diffusers import Flux2KleinPipeline
    model = 'black-forest-labs/FLUX.2-klein-4B'
    revision = 'e7b7dc27f91deacad38e78976d1f2b499d76a294'
    prompt = 'A studio photograph of exactly three red apples to the left of one blue ceramic cup on a white table. No other objects.'
    receipt = dict(model=model, revision=revision, prompt=prompt, seed=6910,
                   width=1024, height=1024, steps=4, guidance_scale=1.0,
                   torch=torch.__version__, diffusers=diffusers.__version__,
                   transformers=transformers.__version__, gpu=torch.cuda.get_device_name(0),
                   source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   prompt_rewriting=False, human_reference_available=False)
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    started = time.perf_counter()
    pipe = Flux2KleinPipeline.from_pretrained(model, revision=revision,
                                             torch_dtype=torch.bfloat16).to('cuda')
    torch.cuda.synchronize()
    load_seconds = time.perf_counter()-started
    torch.cuda.reset_peak_memory_stats()
    started = time.perf_counter()
    image = pipe(prompt=prompt, height=1024, width=1024, guidance_scale=1.0,
                 num_inference_steps=4, generator=torch.Generator(device='cuda').manual_seed(6910)).images[0]
    torch.cuda.synchronize()
    timing = dict(load_seconds=load_seconds, inference_seconds=time.perf_counter()-started,
                  peak_memory_bytes=torch.cuda.max_memory_allocated(), image_size=list(image.size))
    image.save(args.output/'image.png')
    (args.output/'timing.json').write_text(json.dumps(timing,indent=2),encoding='utf-8')
    print(json.dumps(timing),flush=True)


if __name__ == '__main__': main()
