"""Freeze then evaluate backend calibration and availability sensitivities."""
import csv
import hashlib
import json
import math
from pathlib import Path
try:
    from .atomic_availability import unavailable_reasons
    from .build_exploratory_selection_freeze import BASE, ROOT
    from .calibrate_automatic_features import predict
    from .evaluate_audit_selection import evaluate, read_unique
except ImportError:
    from atomic_availability import unavailable_reasons
    from build_exploratory_selection_freeze import BASE, ROOT
    from calibrate_automatic_features import predict
    from evaluate_audit_selection import evaluate, read_unique


def backend_scores(original, qwen, gemma, qmap, gmap, threshold, calibration):
    if calibration not in ('identity', 'isotonic'):
        raise ValueError('unknown calibration')
    unavailable = bool(unavailable_reasons(qwen, threshold) or unavailable_reasons(gemma, threshold))
    target = float(original['audited_score'])
    fallback = abs(float(original['judge_1_score']) - float(original['judge_2_score']))
    if unavailable:
        return fallback, fallback, False
    values = [qwen['atomic_mean_raw'], gemma['atomic_mean_raw']]
    if any(not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 1 for v in values):
        raise ValueError('invalid available aggregate')
    if calibration == 'isotonic':
        values = [predict(qmap, values[0]), predict(gmap, values[1])]
    return abs(target - values[0]), abs(target - values[1]), True


def main():
    sources = {
        'qwen': ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json',
        'gemma': BASE / 'test/gemma-atomic.json',
        'qmap': BASE / 'qwen-atomic-calibration.json',
        'gmap': BASE / 'gemma-atomic-calibration.json',
        'original': ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
        'manifest': ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
    }
    data = {key: json.loads(path.read_text(encoding='utf-8'))
            for key, path in sources.items() if key not in ('original', 'manifest')}
    original, manifest = read_unique(sources['original']), read_unique(sources['manifest'])
    qwen = {r['sample_id']: r for r in data['qwen']['results']}
    gemma = {r['sample_id']: r for r in data['gemma']['results']}
    if any(set(value) != set(original) for value in (qwen, gemma, manifest)):
        raise ValueError('source ID mismatch')
    frozen = []
    for threshold in (0.1, 0.5, 0.9):
        for calibration in ('identity', 'isotonic'):
            signals = {sid: backend_scores(row, qwen[sid], gemma[sid],
                       data['qmap']['model'], data['gmap']['model'], threshold, calibration)
                       for sid, row in original.items()}
            for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
                pool_ids = [sid for sid in original if pool == 'all' or manifest[sid]['experiment_pool'] == pool]
                for scope in ('with_shared_fallback', 'common_available_only'):
                    ids = [sid for sid in pool_ids if scope == 'with_shared_fallback' or signals[sid][2]]
                    if not ids:
                        raise ValueError('empty sensitivity pool')
                    for fraction in (0.05, 0.1, 0.2):
                        budget = math.ceil(len(ids) * fraction)
                        selected = {backend: sorted(ids, key=lambda sid: (-signals[sid][index], sid))[:budget]
                                    for index, backend in enumerate(('qwen', 'gemma'))}
                        frozen.append({'threshold': threshold, 'calibration': calibration,
                                       'pool': pool, 'scope': scope, 'fraction': fraction,
                                       'pool_ids': ids, 'selected': selected,
                                       'union_unavailable_count': sum(not signals[sid][2] for sid in pool_ids)})
    freeze_path = BASE / 'backend-sensitivity-freeze.json'
    receipt = {'analysis_status': 'exploratory_post_reveal_not_new_blind_test',
               'labels_read_by_selection_phase': False,
               'calibration_sensitivity_rule': 'reuse fixed primary development maps; no refit or tuning',
               'source_sha256': {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in sources.items()},
               'selections': frozen}
    with freeze_path.open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    # Only after the complete supplemental freeze has been persisted, read labels.
    labels = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv')
    results = []
    for entry in frozen:
        ids = entry['pool_ids']
        for backend, selected in entry['selected'].items():
            result = evaluate({sid: original[sid] for sid in ids},
                              {sid: labels[sid] for sid in ids},
                              {sid: {'sample_id': sid} for sid in selected}, 0.25, 0.1)
            metadata = {k: v for k, v in entry.items() if k not in ('pool_ids', 'selected')}
            results.append({**metadata, 'backend': backend, **result})
    output = ROOT / 'research/artifacts/exploratory_backend_sensitivity_metrics.csv'
    with output.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)
    print(json.dumps({'selection_pairs': len(frozen), 'metric_rows': len(results),
                      'freeze_sha256': hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                      'metrics_sha256': hashlib.sha256(output.read_bytes()).hexdigest()}))


if __name__ == '__main__':
    main()
