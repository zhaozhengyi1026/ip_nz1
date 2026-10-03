"""Separate development-only analysis of revision-pinned new VLM scores."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from calibrate_automatic_features import select_calibrator
from check_expanded_vlm_canary import validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--manifest', type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    receipt = json.loads((args.run / 'receipt.json').read_text(encoding='utf-8'))
    scores_path = args.run / 'scores.jsonl'
    scores = [json.loads(line) for line in scores_path.read_text(encoding='utf-8').splitlines()]
    validation = validate(receipt, scores, 400)
    root = Path('research/artifacts')
    canonical_manifest = root / 'evalmuse_replacement_development_400_manifest.csv'
    manifest = args.manifest or canonical_manifest
    if args.manifest:
        def read_manifest(path):
            with path.open(encoding='utf-8-sig', newline='') as handle:
                return list(csv.DictReader(handle))
        if read_manifest(manifest) != read_manifest(canonical_manifest):
            raise ValueError('remote manifest content differs from canonical development manifest')
    label_path = root / 'evalmuse_replacement_development_400_hidden_labels.csv'
    with manifest.open(encoding='utf-8-sig', newline='') as handle:
        members = {r['sample_id'] for r in csv.DictReader(handle)}
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    if len(members) != 400 or members != set(receipt['sample_ids']) or digest(manifest) != receipt['manifest_sha256']:
        raise ValueError('development manifest mismatch')
    with label_path.open(encoding='utf-8-sig', newline='') as handle:
        labels = list(csv.DictReader(handle))
    targets = {r['sample_id']: float(r['human_score_01']) for r in labels}
    if len(labels) != 400 or set(targets) != members:
        raise ValueError('development label membership mismatch')
    ids = sorted(members)
    by_id = {r['sample_id']: r for r in scores}
    xs, ys = [by_id[k]['normalized_yes'] for k in ids], [targets[k] for k in ids]
    if not all(math.isfinite(y) and 0 <= y <= 1 for y in ys):
        raise ValueError('invalid targets')
    fitted, report = select_calibrator(ids, xs, ys, 5, 6910)
    raw = {'rmse': math.sqrt(sum((x-y)**2 for x,y in zip(xs,ys))/400),
           'mae': sum(abs(x-y) for x,y in zip(xs,ys))/400}
    report['candidates']['identity'] = dict(raw)
    chosen = min(report['candidates'], key=lambda k:
        (report['candidates'][k]['rmse'], report['candidates'][k]['mae'], k))
    if chosen == 'identity':
        fitted = {'method': 'identity'}
    report['chosen_method'] = chosen
    result = {'status': 'post_reveal_development_only', 'model': receipt['model'],
              'revision': receipt['revision'], 'test_labels_read': False,
              'validation': validation, 'raw': raw, 'calibration': report,
              'fitted_model': fitted, 'folds': 5, 'seed': 6910,
              'manifest_sha256': digest(manifest), 'labels_sha256': digest(label_path),
              'scores_sha256': digest(scores_path), 'analysis_source_sha256': digest(Path(__file__))}
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps({'model': receipt['model'], 'rows': 400, 'raw': raw, 'chosen': chosen}))


if __name__ == '__main__':
    main()
