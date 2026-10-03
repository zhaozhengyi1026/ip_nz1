"""Development-only, revision-pinned expanded VLM canary."""
import argparse
import csv
import hashlib
import json
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--model-family', choices=('gemma4', 'qwen38'), default='gemma4')
    parser.add_argument('--sample-count', type=int, choices=(4, 400), default=4)
    parser.add_argument('--pool', choices=('development', 'test'), default='development')
    args = parser.parse_args()
    import torch
    import transformers
    from PIL import Image
    from transformers import AutoProcessor, Gemma4ForConditionalGeneration, Qwen3_5ForConditionalGeneration
    if args.model_family == 'gemma4':
        model_id = 'google/gemma-4-26B-A4B-it'
        revision = '4d7ae4984b7db7de8f8457170b3f1a419ee76d52'
        model_class = Gemma4ForConditionalGeneration
        backend = {'experts_implementation': 'eager'}
    else:
        model_id = 'Qwen/Qwen3.8-27B'
        revision = '1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0'
        model_class = Qwen3_5ForConditionalGeneration
        backend = {}
    manifest = Path('research/artifacts/evalmuse_replacement_development_400_manifest.csv'
                    if args.pool == 'development' else 'research/artifacts/evalmuse_test_2600_manifest.csv')
    with manifest.open(encoding='utf-8-sig', newline='') as handle:
        records = list(csv.DictReader(handle))
        if args.pool == 'development':
            records = [r for r in records if r['split'] == 'replacement_development']
        count = args.sample_count if args.pool == 'development' else 2600
        rows = sorted(records, key=lambda r: r['sample_id'])[:count]
    if len(rows) != count or len({r['sample_id'] for r in rows}) != count:
        raise ValueError('requested development images missing')
    image_root = Path('data/evalmuse_replacement_400/images' if args.pool == 'development'
                      else 'data/evalmuse_test_2600/images')
    paths = []
    for row in rows:
        relative = Path(row['img_path'].replace('\\', '/'))
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('unsafe image path')
        path = image_root / relative
        if not path.is_file():
            raise FileNotFoundError(path)
        paths.append(path)
    args.output.mkdir(parents=True, exist_ok=False)
    receipt = {'model': model_id, 'revision': revision, 'sample_ids': [r['sample_id'] for r in rows],
               'manifest_sha256': hashlib.sha256(manifest.read_bytes()).hexdigest(),
               'source_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'torch': torch.__version__, 'transformers': transformers.__version__,
               'gpu': torch.cuda.get_device_name(0), 'human_labels_read': False,
               'selection_rule': f'first {count} sorted {args.pool} sample IDs', 'pool': args.pool}
    (args.output / 'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(json.dumps(receipt), flush=True)
    torch.manual_seed(6910)
    started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(model_id, revision=revision)
    model = model_class.from_pretrained(
        model_id, revision=revision, dtype=torch.bfloat16, device_map='cuda:0',
        **backend).eval()
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - started
    variants = {s: processor.tokenizer.encode(s, add_special_tokens=False)
                for s in ('Yes', ' yes', 'YES', 'No', ' no', 'NO')}
    yes = sorted({ids[0] for s, ids in variants.items() if s.lower().strip() == 'yes' and len(ids) == 1})
    no = sorted({ids[0] for s, ids in variants.items() if s.lower().strip() == 'no' and len(ids) == 1})
    if not yes or not no or set(yes) & set(no):
        raise ValueError('invalid binary token sets')
    (args.output / 'load.json').write_text(json.dumps({'load_seconds': load_seconds,
        'token_variants': variants, 'yes_ids': yes, 'no_ids': no,
        'peak_memory_bytes': torch.cuda.max_memory_allocated()}, indent=2), encoding='utf-8')
    with (args.output / 'scores.jsonl').open('x', encoding='utf-8') as output:
        for row, path in zip(rows, paths):
            with Image.open(path) as opened:
                image = opened.convert('RGB')
                messages = [{'role': 'user', 'content': [{'type': 'image', 'image': image},
                    {'type': 'text', 'text': 'Does this image accurately match the following description? '
                     'Answer only Yes or No. Description: ' + row['prompt']}]}]
                inputs = processor.apply_chat_template(messages, tokenize=True,
                    add_generation_prompt=True, enable_thinking=False, return_dict=True,
                    return_tensors='pt').to(model.device)
            torch.cuda.reset_peak_memory_stats()
            torch.cuda.synchronize()
            started = time.perf_counter()
            with torch.inference_mode():
                generated = model.generate(**inputs, max_new_tokens=8, do_sample=False,
                    return_dict_in_generate=True, output_scores=True)
            torch.cuda.synchronize()
            logits = generated.scores[0][0].float()
            probs = torch.softmax(logits, dim=-1)
            yp, np = probs[yes].sum().item(), probs[no].sum().item()
            result = {'sample_id': row['sample_id'], 'yes_probability': yp, 'no_probability': np,
                'yes_no_mass': yp + np, 'normalized_yes': yp / (yp + np),
                'input_tokens': inputs['input_ids'].shape[-1],
                'answer': processor.tokenizer.decode(generated.sequences[0, inputs['input_ids'].shape[-1]:],
                                                     skip_special_tokens=True),
                'inference_seconds': time.perf_counter() - started,
                'peak_memory_bytes': torch.cuda.max_memory_allocated()}
            output.write(json.dumps(result) + '\n')
            output.flush()
            print(json.dumps(result), flush=True)


if __name__ == '__main__':
    main()
