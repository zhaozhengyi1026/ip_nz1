"""Build only development metadata; no images or human ratings are accessed."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

MODELS = ('DALLE_3','SDXL_Turbo','DeepFloyd_I_XL_v1','Midjourney_6','SDXL_2_1','SDXL_Base')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prompts', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.receipt.exists():
        raise FileExistsError('refusing to overwrite development inputs')
    freeze_path = Path('research/artifacts/genai_prompt_split_freeze_2026-10-04.json')
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    if hashlib.sha256(args.prompts.read_bytes()).hexdigest() != freeze['input_sha256']:
        raise ValueError('prompt projection changed')
    prompts = {r['prompt_group']:r['prompt'] for r in json.loads(args.prompts.read_text(encoding='utf-8'))['samples']}
    dev = {k for c in freeze['development_components'] for k in c}
    reserve = {k for c in freeze['reserve_components'] for k in c}
    if dev & reserve or dev | reserve != set(prompts):
        raise ValueError('invalid frozen split')
    # Same deterministic component order as membership freeze, no success-based choices.
    canary = [min(c) for c in freeze['development_components'][:4]]
    rows = []
    for identity in sorted(dev):
        if len(identity) != 5 or not identity.isdigit():
            raise ValueError('unsafe source identity')
        for model in MODELS:
            rows.append(dict(sample_id=hashlib.sha256(f'genai1600:{identity}:{model}'.encode()).hexdigest()[:20],
                             prompt_group=identity, prompt=prompts[identity], generator=model,
                             img_path=f'{model}/{identity}.jpeg', experiment_pool='development',
                             canary=int(identity in canary)))
    with args.output.open('x',encoding='utf-8',newline='') as handle:
        writer = csv.DictWriter(handle,fieldnames=list(rows[0]))
        writer.writeheader();writer.writerows(rows)
    receipt = dict(status='development_metadata_only_not_acquired_images', models=MODELS,
                   development_prompts=len(dev), planned_images=len(rows), canary_prompts=canary,
                   canary_images=4*len(MODELS), reserve_images_in_manifest=0,
                   human_rating_values_read=False, image_existence_checked=False,
                   freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                   manifest_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                   source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with args.receipt.open('x', encoding='utf-8',newline='\n') as handle:
        json.dump(receipt,handle,indent=2)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
