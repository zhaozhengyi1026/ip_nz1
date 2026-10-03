"""Evaluate fixed new-pair selections against the unchanged original target."""
import argparse
import hashlib
import json
from pathlib import Path
from evaluate_audit_selection import evaluate, read_unique
from bootstrap_audit_difference import bootstrap_differences


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--selections', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    selection = json.loads(args.selections.read_text(encoding='utf-8'))
    if selection['human_labels_read'] is not False or len(selection['selections']) != 9:
        raise ValueError('invalid label-free selection receipt')
    root = Path('research/artifacts')
    old = json.loads((root/'evalmuse_test_2600_selection_freeze.json').read_text(encoding='utf-8'))
    features_path = root/'evalmuse_test_2600_calibrated_automatic_features.csv'
    if hashlib.sha256(features_path.read_bytes()).hexdigest() != old['input_sha256']['automatic_features']:
        raise ValueError('original feature hash mismatch')
    features = read_unique(features_path)
    manifest = read_unique(root/'evalmuse_test_2600_manifest.csv')
    labels = read_unique(root/'evalmuse_test_2600_hidden_labels.csv')
    if len(features) != 2600 or set(features) != set(manifest) or set(features) != set(labels):
        raise ValueError('original evaluation identity mismatch')
    pool_mapping = {'all':'all', 'test_seen_generators':'seen_generators',
                    'test_heldout_generator':'heldout_generator'}
    budget_mapping = {.05:'b05', .10:'b10', .20:'b20'}
    output = []
    seen = set()
    for cell in selection['selections']:
        key = (cell['pool'], cell['fraction'])
        if key in seen: raise ValueError('duplicate cell')
        seen.add(key)
        pool, fraction = key
        ids = {k for k in features if pool == 'all' or manifest[k]['experiment_pool'] == pool}
        chosen = set(cell['sample_ids'])
        budget = int(len(ids)*fraction+.5)
        if len(chosen) != budget or cell['budget'] != budget or not chosen <= ids:
            raise ValueError('invalid selection budget or pool')
        pf, pl = ({k:features[k] for k in sorted(ids)}, {k:labels[k] for k in sorted(ids)})
        endpoints = evaluate(pf, pl, {k:{} for k in chosen}, .25, .10)
        controls = old['pools'][pool_mapping[pool]]['budgets'][budget_mapping[fraction]]['deterministic']
        contrasts = {}
        for control in ('disagreement', 'discrepancy'):
            contrasts[control] = bootstrap_differences(pf, pl, chosen, set(controls[control]), .25, 2000, 6910)
        output.append({'pool':pool, 'fraction':fraction, 'endpoints':endpoints, 'contrasts':contrasts})
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump({'status':'post_reveal_exploratory', 'original_target_unchanged':True,
                   'selection_sha256':hashlib.sha256(args.selections.read_bytes()).hexdigest(),
                   'primary':'all/10% error recall difference versus original disagreement',
                   'results':output}, handle, indent=2)
    print('evaluated nine fixed cells; primary contrast and secondary controls separated')


if __name__ == '__main__': main()
