"""Evaluate the independently verified post-reveal uniform-random supplement."""
import argparse
import csv
import json
import statistics
from pathlib import Path
from check_uniform_random_freeze import check


def keyed(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    result = {r['sample_id']: r for r in rows}
    if len(result) != len(rows):
        raise ValueError('duplicate source IDs')
    return result


def main():
    parser = argparse.ArgumentParser()
    for name in ('manifest', 'freeze', 'features', 'labels', 'output'):
        parser.add_argument('--' + name, type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    verification = check(args.manifest, args.freeze)  # before label access
    features, labels = keyed(args.features), keyed(args.labels)
    manifest = keyed(args.manifest)
    manifest = {k: v for k, v in manifest.items() if v['experiment_pool'] != 'development'}
    if set(features) != set(manifest) or set(labels) != set(manifest):
        raise ValueError('feature/label membership mismatch')
    errors = {k: abs(float(features[k]['audited_score']) - float(labels[k]['human_score_01']))
              for k in manifest}
    groups = json.loads(args.freeze.read_text(encoding='utf-8'))['selections']
    observations = []
    for selection in groups:
        pool = selection['pool']
        members = {k for k, row in manifest.items() if pool == 'all' or row['experiment_pool'] == pool}
        chosen = set(selection['sample_ids'])
        significant = {k for k in members if errors[k] > .25}
        common = set()
        for k in members:
            s1 = float(features[k]['judge_1_score'])
            s2 = float(features[k]['judge_2_score'])
            target = float(labels[k]['human_score_01'])
            if abs(s1-s2) <= .10 and abs(s1-target) > .25 and abs(s2-target) > .25 and (s1-target)*(s2-target) > 0:
                common.add(k)
        mass = sum(errors[k] for k in members)
        recall = len(chosen & significant) / len(significant) if significant else None
        item = {k: selection[k] for k in ('pool', 'fraction', 'budget', 'seed')}
        item.update(recall=recall, precision=len(chosen & significant) / len(chosen),
            captured_error_mass=sum(errors[k] for k in chosen) / mass if mass else None,
            common_error_recall=len(chosen & common) / len(common) if common else None,
            unselected_mean_error=sum(errors[k] for k in members - chosen) / len(members - chosen),
            selected_missing_atomic_count=sum(features[k]['atomic_failure'].lower() == 'true' for k in chosen))
        observations.append(item)
    aggregates = []
    for pool, fraction in sorted({(r['pool'], r['fraction']) for r in observations}):
        rows = [r for r in observations if r['pool'] == pool and r['fraction'] == fraction]
        result = {'pool': pool, 'fraction': fraction, 'seeds': len(rows)}
        for metric in ('recall', 'precision', 'captured_error_mass', 'common_error_recall',
                       'unselected_mean_error', 'selected_missing_atomic_count'):
            values = [r[metric] for r in rows if r[metric] is not None]
            result[metric] = {'mean': statistics.mean(values),
                             'seed_standard_deviation': statistics.stdev(values)} if values else None
        aggregates.append(result)
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / 'seed_metrics.csv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(observations[0]))
        writer.writeheader()
        writer.writerows(observations)
    (args.output / 'aggregates.json').write_text(json.dumps({'verification': verification,
        'status': 'post_reveal_exploratory', 'variability': 'between-seed; not population confidence intervals',
        'aggregates': aggregates}, indent=2), encoding='utf-8')
    print(json.dumps({'seed_rows': len(observations), 'aggregate_cells': len(aggregates)}))


if __name__ == '__main__':
    main()
