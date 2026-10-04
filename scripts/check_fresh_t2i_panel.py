"""Check complete frozen T2I output grid and PNG integrity; not visual quality."""
import argparse
import hashlib
import json
import math
import struct
from pathlib import Path


def validate(panel, receipt, rows, run, model_key='flux2'):
    if receipt.get('human_labels_available') is not False or receipt.get('prompt_rewriting') is not False:
        raise ValueError('generation-only literal prompt scope required')
    definition = panel['models'][model_key]
    if any(receipt[key]!=definition[key] for key in ('model','revision')):
        raise ValueError('model identity mismatch')
    prompts = {r['prompt_id']:r for r in panel['prompts']}
    expected = {(key,seed) for key in prompts for seed in panel['seeds']}
    observed = [(r['prompt_id'],r['seed']) for r in rows]
    if len(observed)!=len(expected) or set(observed)!=expected:
        raise ValueError('missing or duplicate generations')
    for row in rows:
        prompt = prompts[row['prompt_id']]
        if row['prompt']!=prompt['prompt'] or row['category']!=prompt['category']:
            raise ValueError('prompt changed')
        if type(row['success']) is not bool or not math.isfinite(row['attempt_seconds']) or row['attempt_seconds']<=0:
            raise ValueError('invalid result timing/status')
        if row['success']:
            name = f"{row['prompt_id']}-{row['seed']}.png"
            if row['image_file']!=name: raise ValueError('image filename mismatch')
            raw = (run/name).read_bytes()
            if hashlib.sha256(raw).hexdigest()!=row['image_sha256']: raise ValueError('image hash mismatch')
            if raw[:8]!=b'\x89PNG\r\n\x1a\n' or raw[12:16]!=b'IHDR': raise ValueError('invalid PNG header')
            dimensions = list(struct.unpack('>II',raw[16:24]))
            if dimensions!=[1024,1024] or row['image_size']!=dimensions: raise ValueError('image dimensions mismatch')
        elif not row.get('error'): raise ValueError('failure explanation missing')
    return dict(completed_attempts=len(rows),successful_images=sum(r['success'] for r in rows),
                failed_attempts=sum(not r['success'] for r in rows),visual_quality_certified=False,
                png_check='SHA256, signature and IHDR dimensions; not full decoder validation')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--panel',type=Path,required=True)
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--model-key',choices=('flux2','ming'),default='flux2')
    args = parser.parse_args()
    panel = json.loads(args.panel.read_text(encoding='utf-8'))
    receipt = json.loads((args.run/'receipt.json').read_text(encoding='utf-8'))
    if receipt['panel_sha256']!=hashlib.sha256(args.panel.read_bytes()).hexdigest():
        raise ValueError('panel provenance mismatch')
    rows = [json.loads(line) for line in (args.run/'results.jsonl').read_text(encoding='utf-8').splitlines()]
    print(json.dumps(validate(panel,receipt,rows,args.run,args.model_key),indent=2))


if __name__ == '__main__': main()
