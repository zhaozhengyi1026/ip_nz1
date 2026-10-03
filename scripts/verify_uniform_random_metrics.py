"""Cross-check supplement seed metrics using the historical endpoint evaluator."""
import argparse
import json
import math
from pathlib import Path
from evaluate_audit_selection import evaluate, read_unique


def main():
    parser = argparse.ArgumentParser()
    for key in ('manifest', 'freeze', 'features', 'labels', 'metrics'):
        parser.add_argument('--'+key, type=Path, required=True)
    args = parser.parse_args()
    manifest, features, labels = map(read_unique, (args.manifest, args.features, args.labels))
    import csv
    with args.metrics.open(encoding='utf-8', newline='') as handle:
        observed = {(r['pool'], float(r['fraction']), int(r['seed'])): r for r in csv.DictReader(handle)}
    groups = json.loads(args.freeze.read_text(encoding='utf-8'))['selections']
    if len(observed) != 900 or len(groups) != 900:
        raise ValueError('incomplete grid')
    checked = 0
    mapping = {'recall': 'error_recall', 'precision': 'precision',
               'captured_error_mass': 'captured_error_mass_fraction',
               'common_error_recall': 'common_error_recall', 'unselected_mean_error': 'unselected_mean_error'}
    for group in groups:
        ids = {k for k in features if group['pool'] == 'all' or manifest[k]['experiment_pool'] == group['pool']}
        result = evaluate({k: features[k] for k in ids}, {k: labels[k] for k in ids},
                          {k: {} for k in group['sample_ids']}, .25, .10)
        row = observed[(group['pool'], group['fraction'], group['seed'])]
        for actual, expected in mapping.items():
            value = result[expected]
            if value is None:
                if row[actual] != '': raise ValueError('undefined metric mismatch')
            elif not math.isclose(float(row[actual]), value, rel_tol=1e-10, abs_tol=1e-12):
                raise ValueError(f'{actual} mismatch')
            checked += 1
    print(json.dumps({'verified_seed_metrics': checked, 'selection_groups': 900,
                      'scope': 'five historical endpoints; missing-atomic counts and aggregates not certified'}))


if __name__ == '__main__':
    main()
