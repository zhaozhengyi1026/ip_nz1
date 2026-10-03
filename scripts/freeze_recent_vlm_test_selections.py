"""Apply fixed calibrators and freeze new-pair acquisition without labels."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from calibrate_automatic_features import predict
from check_expanded_vlm_canary import validate


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    for name in ('qwen', 'gemma', 'freeze', 'manifest', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    freeze = json.loads(args.freeze.read_text(encoding='utf-8'))
    source_hash = freeze['sources']['scripts/run_expanded_vlm_canary.py']
    manifest_hash = freeze['sources']['research/artifacts/evalmuse_test_2600_manifest.csv']
    if digest(args.manifest) != manifest_hash: raise ValueError('manifest hash mismatch')
    with args.manifest.open(encoding='utf-8-sig', newline='') as handle:
        manifest_rows = list(csv.DictReader(handle))
    members = {r['sample_id']: r for r in manifest_rows}
    if len(manifest_rows) != 2600 or len(members) != 2600: raise ValueError('invalid manifest')
    channels, provenance = {}, {}
    for name, run in [('qwen38', args.qwen), ('gemma4', args.gemma)]:
        receipt_path, scores_path = run/'receipt.json', run/'scores.jsonl'
        receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
        rows = [json.loads(line) for line in scores_path.read_text(encoding='utf-8').splitlines()]
        validate(receipt, rows, 2600)
        definition = freeze['models'][name]
        if receipt['model'] != definition['model'] or receipt['revision'] != definition['revision']:
            raise ValueError('model identity mismatch')
        if receipt['source_sha256'] != source_hash or receipt['manifest_sha256'] != manifest_hash:
            raise ValueError('inference source/manifest mismatch')
        if set(receipt['sample_ids']) != set(members): raise ValueError('membership mismatch')
        channels[name] = {r['sample_id']: predict(definition['calibrator'], r['normalized_yes']) for r in rows}
        provenance[name] = {'receipt_sha256': digest(receipt_path), 'scores_sha256': digest(scores_path)}
    disagreement = {k: abs(channels['qwen38'][k]-channels['gemma4'][k]) for k in members}
    pools = {'all': list(members)}
    for k, row in members.items(): pools.setdefault(row['experiment_pool'], []).append(k)
    selections = []
    for pool, ids in pools.items():
        ranked = sorted(ids, key=lambda k: (-disagreement[k], k))
        for fraction in (.05, .10, .20):
            budget = int(len(ids)*fraction+.5)
            selections.append({'pool': pool, 'fraction': fraction, 'budget': budget, 'sample_ids': ranked[:budget]})
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump({'status': 'post_reveal_exploratory', 'human_labels_read': False,
                   'stage_freeze_sha256': digest(args.freeze), 'provenance': provenance,
                   'selections': selections}, handle, indent=2)
    print(json.dumps({'selection_groups': len(selections), 'human_labels_read': False}))


if __name__ == '__main__': main()
