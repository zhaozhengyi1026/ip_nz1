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
        missing = sum(features[k]['atomic_failure'].strip().lower() == 'true' for k in group['sample_ids'])
        if int(row['selected_missing_atomic_count']) != missing:
            raise ValueError('atomic failure-flag count mismatch')
        checked += 1
    aggregate_path = args.metrics.with_name('aggregates.json')
    aggregates = json.loads(aggregate_path.read_text(encoding='utf-8'))['aggregates']
    if len(aggregates) != 9:
        raise ValueError('aggregate grid mismatch')
    aggregate_checks = 0
    for cell in aggregates:
        seed_rows = [row for (pool, fraction, seed), row in observed.items()
                     if pool == cell['pool'] and fraction == cell['fraction']]
        if len(seed_rows) != 100 or cell['seeds'] != 100:
            raise ValueError('aggregate seed count mismatch')
        for metric in (*mapping, 'selected_missing_atomic_count'):
            values = [float(row[metric]) for row in seed_rows if row[metric] != '']
            if not values:
                if cell[metric] is not None: raise ValueError('undefined aggregate mismatch')
                continue
            mean = math.fsum(values) / len(values)
            sd = math.sqrt(math.fsum((value-mean)**2 for value in values)/(len(values)-1))
            for key, value in [('mean', mean), ('seed_standard_deviation', sd)]:
                if not math.isclose(cell[metric][key], value, rel_tol=1e-10, abs_tol=1e-12):
                    raise ValueError('aggregate arithmetic mismatch')
                aggregate_checks += 1
    print(json.dumps({'verified_seed_metrics': checked, 'selection_groups': 900,
                      'verified_aggregate_values': aggregate_checks,
                      'scope': 'five historical endpoints, atomic failure-flag counts, nine aggregates'}))


if __name__ == '__main__':
    main()
