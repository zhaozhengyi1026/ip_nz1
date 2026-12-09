"""Generate exactly two frozen pilot prompts using the cached FLUX2 model.

Technical smoke only, not either of the proposed original-paper generator arms.
"""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import time

try:
    from .run_geneval2_scores import file_hash, publish
except ImportError:
    from run_geneval2_scores import file_hash, publish

MODEL = 'black-forest-labs/FLUX.2-klein-4B'
REVISION = 'e7b7dc27f91deacad38e78976d1f2b499d76a294'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    panel = json.loads(args.panel.read_text(encoding='utf-8'))
    if file_hash(args.panel) != 'af8dec0dd82b84d56b98ddf02dc8f76aadedc48e43eeded45c6fe21d638dfe08':
        raise ValueError('frozen panel hash mismatch')
    args.output.mkdir(parents=True, exist_ok=False)
    import torch
    import diffusers
    import transformers
    from diffusers import Flux2KleinPipeline
    if not torch.cuda.is_available():
        raise RuntimeError('GPU allocation required')
    publish(args.output/'generation.json', {
        'purpose': 'technical_smoke_not_formal_generator_comparison', 'model': MODEL, 'revision': REVISION,
        'panel_sha256': file_hash(args.panel), 'source_sha256': file_hash(Path(__file__)),
        'prompt_ids': [row['prompt_id'] for row in panel[:2]], 'image_count': 2,
        'width': 1024, 'height': 1024, 'steps': 4, 'guidance_scale': 1.0,
        'seed_rule': '6910 + source_row_index_0based', 'rewriting': False,
        'timestamp_utc': datetime.now(timezone.utc).isoformat(),
        'torch': torch.__version__, 'transformers': transformers.__version__, 'diffusers': diffusers.__version__,
        'gpu': torch.cuda.get_device_name(0)})
    pipe = Flux2KleinPipeline.from_pretrained(MODEL, revision=REVISION, torch_dtype=torch.bfloat16,
                                              local_files_only=True).to('cuda')
    manifest = []
    for row in panel[:2]:
        seed = 6910+row['source_row_index_0based']
        started = time.perf_counter()
        image = pipe(prompt=row['prompt'], height=1024, width=1024, num_inference_steps=4,
                     guidance_scale=1.0, generator=torch.Generator(device='cuda').manual_seed(seed)).images[0]
        torch.cuda.synchronize()
        path = args.output/(row['prompt_id']+'.png')
        image.save(path)
        record = {'sample_id': 'flux2-smoke-'+row['prompt_id'], 'prompt_id': row['prompt_id'],
                  'generator': MODEL+'@'+REVISION, 'image_path': path.name,
                  'image_sha256': file_hash(path), 'seed': seed,
                  'generation_seconds': time.perf_counter()-started}
        publish(args.output/(row['prompt_id']+'-generation.json'), record)
        manifest.append(record)
        print(json.dumps(record), flush=True)
    # Manifest is a list for the scoring CLI; publish accepts any JSON value.
    publish(args.output/'manifest.json', manifest)


if __name__ == '__main__':
    main()
