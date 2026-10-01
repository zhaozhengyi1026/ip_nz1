"""Exact cluster-sufficient-statistic bootstrap for frozen sensitivity pairs."""
import hashlib
import json
import random
from functools import lru_cache
import numpy as np
try:
    from .build_exploratory_selection_freeze import BASE, ROOT
    from .evaluate_audit_selection import read_unique
    from .bootstrap_audit_difference import percentile
    from .verify_exploratory_sensitivity_freeze import main as verify
except ImportError:
    from build_exploratory_selection_freeze import BASE, ROOT
    from evaluate_audit_selection import read_unique
    from bootstrap_audit_difference import percentile
    from verify_exploratory_sensitivity_freeze import main as verify


@lru_cache(maxsize=12)
def draws(group_count, replicates, seed):
    rng = random.Random(seed)
    counts = np.zeros((replicates, group_count), dtype=np.int32)
    for row in counts:
        for _ in range(group_count):
            row[rng.randrange(group_count)] += 1
    return counts


def paired(features, labels, selected_a, selected_b, replicates=2000, seed=6910):
    if not features or set(features) != set(labels) or not selected_a <= set(features) or not selected_b <= set(features):
        raise ValueError('invalid bootstrap pool or selection')
    names = sorted({r['prompt_group'] for r in features.values()})
    groups = {name: i for i, name in enumerate(names)}
    stats = np.zeros((len(names), 8))
    for sid, row in features.items():
        error = abs(float(row['audited_score']) - float(labels[sid]['human_score_01']))
        event = error > .25
        a, b = sid in selected_a, sid in selected_b
        stats[groups[row['prompt_group']]] += (event, error, a, b, a * event, b * event, a * error, b * error)
    sampled = draws(len(names), replicates, seed) @ stats
    observed = stats.sum(axis=0)
    metrics = {}
    for name, numerator_a, numerator_b, denominator_a, denominator_b in (
        ('error_recall', 4, 5, 0, 0), ('precision', 4, 5, 2, 3),
        ('captured_error_mass_fraction', 6, 7, 1, 1)):
        valid = (sampled[:, denominator_a] > 0) & (sampled[:, denominator_b] > 0)
        differences = (sampled[valid, numerator_a] / sampled[valid, denominator_a]
                       - sampled[valid, numerator_b] / sampled[valid, denominator_b]).tolist()
        a = observed[numerator_a] / observed[denominator_a] if observed[denominator_a] else None
        b = observed[numerator_b] / observed[denominator_b] if observed[denominator_b] else None
        metrics[name] = {'method_a': a, 'method_b': b,
                         'difference_a_minus_b': a-b if a is not None and b is not None else None,
                         'ci95_low': percentile(differences, .025) if differences else None,
                         'ci95_high': percentile(differences, .975) if differences else None,
                         'valid_replicates': len(differences), 'skipped_replicates': replicates-len(differences)}
    return {'cluster_unit': 'prompt_group', 'cluster_count': len(names), 'pool_size': len(features),
            'error_threshold': .25, 'replicates': replicates, 'seed': seed, 'metrics': metrics}


def main():
    verify()
    freeze_path = BASE / 'backend-sensitivity-freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    features = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')
    labels = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv')
    results = []
    for entry in freeze['selections']:
        ids = entry['pool_ids']
        result = paired({sid: features[sid] for sid in ids}, {sid: labels[sid] for sid in ids},
                        set(entry['selected']['gemma']), set(entry['selected']['qwen']))
        metadata = {k: v for k, v in entry.items() if k not in ('pool_ids', 'selected')}
        results.append({**metadata, 'method_a': 'gemma', 'method_b': 'qwen', **result})
    receipt = {'analysis_status': freeze['analysis_status'],
               'freeze_sha256': hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
               'implementation_sha256': hashlib.sha256(__import__('pathlib').Path(__file__).read_bytes()).hexdigest(),
               'multiple_comparison_adjustment': 'none; exploratory pointwise intervals',
               'comparisons': results}
    with (ROOT / 'research/artifacts/exploratory_backend_sensitivity_bootstrap.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps({'comparisons_completed': len(results), 'replicates_each': 2000}))


if __name__ == '__main__':
    main()
