"""Publish validated aggregate runtime costs, without exposing individual images."""
import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path
try:
    from scripts.check_fresh_t2i_panel import validate
except ModuleNotFoundError:
    from check_fresh_t2i_panel import validate


def main():
    parser = argparse.ArgumentParser()
    for name in ('panel','run','output'): parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--model-key',choices=('flux2','ming'),default='flux2')
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    panel = json.loads(args.panel.read_text(encoding='utf-8'))
    receipt_path, scores_path = args.run/'receipt.json',args.run/'results.jsonl'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    if receipt['panel_sha256']!=digest(args.panel): raise ValueError('panel mismatch')
    rows = [json.loads(line) for line in scores_path.read_text(encoding='utf-8').splitlines()]
    validation = validate(panel,receipt,rows,args.run,args.model_key)
    load = json.loads((args.run/'load.json').read_text(encoding='utf-8'))['load_seconds']
    if not math.isfinite(load) or load<=0: raise ValueError('invalid load timing')
    values = [row['attempt_seconds'] for row in rows]
    report = dict(model=receipt['model'],revision=receipt['revision'],validation=validation,
        panel_sha256=digest(args.panel),scores_sha256=digest(scores_path),receipt_sha256=digest(receipt_path),
        load_seconds=load,attempt_seconds_sum=math.fsum(values),attempt_seconds_mean=statistics.mean(values),
        attempt_seconds_median=statistics.median(values),attempt_seconds_min=min(values),attempt_seconds_max=max(values),
        peak_memory_bytes=max(row['peak_memory_bytes'] for row in rows),
        timing_boundary='attempt includes generation, PNG saving and image hashing; excludes queue and model load',
        total_recorded_seconds=load+math.fsum(values),
        charged_gpu_hours_inferred=False,model_quality_certified=False,
        process_local_sdpa_compatibility=receipt.get('process_local_sdpa_compatibility',False))
    with args.output.open('x',encoding='utf-8') as handle: json.dump(report,handle,indent=2)
    print(json.dumps(report,indent=2))


if __name__ == '__main__': main()
