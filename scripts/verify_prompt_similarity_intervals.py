"""Reconstruct all prompt-exclusion intervals by direct cluster resampling."""
import hashlib
import itertools
import json
import math
from pathlib import Path
import numpy as np
from verify_reworded_bootstrap_intervals import read, samples

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = ROOT / 'research/artifacts'
    freeze_path = ROOT / 'Temp/prompt-similarity-selection-freeze.json'
    label_path = base / 'evalmuse_test_2600_hidden_labels.csv'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    receipt = json.loads((base / 'exploratory_prompt_similarity_bootstrap.json').read_text(encoding='utf-8'))
    for field, path in (('freeze_sha256', freeze_path), ('label_source_sha256', label_path)):
        if receipt[field] != hashlib.sha256(path.read_bytes()).hexdigest():
            raise ValueError('source hash mismatch')
    features, labels = read(base / 'evalmuse_test_2600_calibrated_automatic_features.csv'), read(label_path)
    entries = {tuple(r[k] for k in ('exclusion_rule', 'pool', 'fraction', 'method', 'seed')): r for r in freeze['selections']}
    pairs = (('combined', 'discrepancy'), ('discrepancy', 'disagreement'), ('discrepancy', 'atomic_only'))
    required = {(rule, pool, fraction, a, b) for rule, pool, fraction, (a, b) in itertools.product(
        freeze['exclusions'], ('all', 'test_seen_generators', 'test_heldout_generator'), (.05, .1, .2), pairs)}
    seen = set()
    for result in receipt['comparisons']:
        key = tuple(result[k] for k in ('exclusion_rule', 'pool', 'fraction', 'method_a', 'method_b'))
        if key not in required or key in seen:
            raise ValueError('comparison coverage mismatch')
        seen.add(key)
        rule, pool, fraction, a, b = key
        ea, eb = [entries[(rule, pool, fraction, m, 6910)] for m in (a, b)]
        ids = ea['pool_ids']
        if ids != eb['pool_ids'] or result['replicates'] != 2000 or result['seed'] != 6910 or result['cluster_unit'] != 'prompt_group':
            raise ValueError('bootstrap design mismatch')
        names = sorted({features[sid]['prompt_group'] for sid in ids})
        grouped = {name: np.zeros(8) for name in names}
        sa, sb = set(ea['selected_ids']), set(eb['selected_ids'])
        for sid in ids:
            error = abs(float(features[sid]['audited_score']) - float(labels[sid]['human_score_01']))
            event = int(error > .25)
            grouped[features[sid]['prompt_group']] += [event, error, int(sid in sa), int(sid in sb),
                event if sid in sa else 0, event if sid in sb else 0, error if sid in sa else 0, error if sid in sb else 0]
        stats = np.array([grouped[name] for name in names])
        draws = samples(len(names))
        resampled = np.empty((2000, 8))
        for start in range(0, 2000, 50):
            resampled[start:start+50] = stats[draws[start:start+50]].sum(axis=1)
        if result['cluster_count'] != len(names) or result['pool_size'] != len(ids):
            raise ValueError('pool mismatch')
        for metric, na, nb, da, db in (('error_recall', 4, 5, 0, 0), ('precision', 4, 5, 2, 3), ('captured_error_mass_fraction', 6, 7, 1, 1)):
            valid = (resampled[:, da] > 0) & (resampled[:, db] > 0)
            delta = resampled[valid, na]/resampled[valid, da] - resampled[valid, nb]/resampled[valid, db]
            stored = result['metrics'][metric]
            if stored['valid_replicates'] != len(delta) or stored['skipped_replicates'] != 2000-len(delta):
                raise ValueError('replicate count mismatch')
            bounds = np.quantile(delta, [.025, .975], method='linear')
            if any(not math.isclose(float(v), stored[k], rel_tol=0, abs_tol=1e-10)
                   for k, v in zip(('ci95_low', 'ci95_high'), bounds)):
                raise ValueError('independent interval mismatch')
    if seen != required:
        raise ValueError('missing comparisons')
    print(json.dumps(dict(valid=True, comparisons_verified=54, metric_intervals_verified=162,
                          replicates_each=2000, production_bootstrap_helpers_used=False)))


if __name__ == '__main__':
    main()
