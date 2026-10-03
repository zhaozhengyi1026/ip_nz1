"""Independently check the saved whole-pool sampling grid before label access."""
import argparse
import csv
import hashlib
import json
import random
from pathlib import Path


def check(manifest, freeze):
    receipt = json.loads(freeze.read_text(encoding='utf-8'))
    if receipt['manifest_sha256'] != hashlib.sha256(manifest.read_bytes()).hexdigest():
        raise ValueError('manifest hash mismatch')
    implementation = Path(__file__).with_name('freeze_uniform_random_supplement.py')
    if receipt['implementation_sha256'] != hashlib.sha256(implementation.read_bytes()).hexdigest():
        raise ValueError('freeze implementation changed')
    if receipt['human_labels_read'] is not False or receipt['original_selections_modified'] is not False:
        raise ValueError('invalid exposure receipt')
    with manifest.open(encoding='utf-8', newline='') as handle:
        rows = [r for r in csv.DictReader(handle) if r['experiment_pool'] != 'development']
    ids = [r['sample_id'] for r in rows]
    if len(ids) != 2600 or len(set(ids)) != 2600:
        raise ValueError('invalid pool membership')
    pools = {'all': sorted(ids)}
    for row in rows:
        pools.setdefault(row['experiment_pool'], []).append(row['sample_id'])
    pools = {key: sorted(value) for key, value in pools.items()}
    expected = {(pool, fraction, seed) for pool in pools for fraction in (.05, .10, .20)
                for seed in range(6910, 7010)}
    observed = set()
    for item in receipt['selections']:
        key = (item['pool'], item['fraction'], item['seed'])
        if key not in expected or key in observed:
            raise ValueError('unexpected or repeated grid cell')
        observed.add(key)
        members = pools[item['pool']]
        budget = int(len(members) * item['fraction'] + .5)
        if item['budget'] != budget or item['sample_ids'] != random.Random(item['seed']).sample(members, budget):
            raise ValueError('saved selection is not the declared whole-pool sample')
    if observed != expected or len(expected) != 900:
        raise ValueError('incomplete grid')
    return {'verified_selection_groups': len(observed), 'human_labels_read': False,
            'freeze_sha256': hashlib.sha256(freeze.read_bytes()).hexdigest()}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(check(args.manifest, args.freeze), indent=2))


if __name__ == '__main__':
    main()
