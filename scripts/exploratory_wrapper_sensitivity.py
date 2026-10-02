"""Freeze wrapper sensitivities before evaluating any label-based metric."""
import csv
import hashlib
import json
import math
from build_resource_template_freeze import BASE, OLD, ROOT
from exploratory_backend_sensitivity import backend_scores
from bootstrap_exploratory_sensitivity import paired
from evaluate_audit_selection import evaluate, read_unique
from verify_resource_calibration import main as verify_calibration
from verify_exploratory_selection_freeze import main as verify_old


def main():
    verify_calibration()
    verify_old()
    paths = dict(original=ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
                 manifest=ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
                 old=ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json',
                 new=BASE / 'test/qwen-verification-atomic.json',
                 old_map=OLD / 'qwen-atomic-calibration.json',
                 new_map=BASE / 'qwen-verification-atomic-calibration.json')
    original, manifest = [read_unique(paths[k]) for k in ('original', 'manifest')]
    data = {k: json.loads(p.read_text(encoding='utf-8')) for k, p in paths.items()
            if k not in ('original', 'manifest')}
    raw = {k: {r['sample_id']: r for r in data[k]['results']} for k in ('old', 'new')}
    if any(set(v) != set(original) for v in (manifest, *raw.values())):
        raise ValueError('source ID mismatch')
    entries = []
    for threshold in (.1, .5, .9):
        for calibration in ('identity', 'isotonic'):
            scores = {sid: backend_scores(row, raw['old'][sid], raw['new'][sid],
                       data['old_map']['model'], data['new_map']['model'], threshold, calibration)
                      for sid, row in original.items()}
            for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
                full = [sid for sid in original if pool == 'all' or manifest[sid]['experiment_pool'] == pool]
                for scope in ('with_shared_fallback', 'common_available_only'):
                    ids = [sid for sid in full if scope == 'with_shared_fallback' or scores[sid][2]]
                    for fraction in (.05, .10, .20):
                        budget = math.ceil(len(ids)*fraction)
                        selected = {k: sorted(ids, key=lambda sid: (-scores[sid][i], sid))[:budget]
                                    for i, k in enumerate(('original', 'verification'))}
                        entries.append(dict(threshold=threshold, calibration=calibration, pool=pool,
                                            scope=scope, fraction=fraction, pool_ids=ids,
                                            union_unavailable_count=sum(not scores[sid][2] for sid in full),
                                            selected=selected))
    freeze_path = BASE / 'wrapper-sensitivity-freeze.json'
    freeze = dict(analysis_status='exploratory_post_reveal_wrapper_sensitivity',
                  labels_read_by_selection_phase=False,
                  source_sha256={k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()},
                  selections=entries)
    with freeze_path.open('x', encoding='utf-8') as handle:
        json.dump(freeze, handle, indent=2)
    labels = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv')
    if set(labels) != set(original):
        raise ValueError('label ID mismatch')
    metrics, comparisons = [], []
    for entry in entries:
        ids = entry['pool_ids']
        subset, ys = {sid: original[sid] for sid in ids}, {sid: labels[sid] for sid in ids}
        metadata = {k: v for k, v in entry.items() if k not in ('pool_ids', 'selected')}
        for wrapper, selected in entry['selected'].items():
            metrics.append(dict(**metadata, wrapper=wrapper,
                                **evaluate(subset, ys, {sid: {'sample_id': sid} for sid in selected}, .25, .10)))
        comparisons.append(dict(**metadata, method_a='verification', method_b='original',
                                **paired(subset, ys, set(entry['selected']['verification']),
                                         set(entry['selected']['original']))))
    output = ROOT / 'research/artifacts'
    with (output / 'exploratory_wrapper_sensitivity_metrics.csv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    with (output / 'exploratory_wrapper_sensitivity_bootstrap.json').open('x', encoding='utf-8') as handle:
        json.dump(dict(analysis_status=freeze['analysis_status'],
                       freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                       multiple_comparison_adjustment='none; exploratory pointwise intervals',
                       comparisons=comparisons), handle, indent=2)
    print(json.dumps(dict(selection_pairs=len(entries), metric_rows=len(metrics),
                          bootstrap_comparisons=len(comparisons), replicates_each=2000)))


if __name__ == '__main__':
    main()
