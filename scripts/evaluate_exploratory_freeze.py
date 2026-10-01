"""Evaluate fixed post-reveal exploratory selections, preserving formal results."""
import csv
import hashlib
import json
from pathlib import Path
from build_exploratory_selection_freeze import BASE, ROOT
from evaluate_audit_selection import evaluate, read_unique
from bootstrap_audit_difference import bootstrap_differences


def main():
    freeze_path = BASE / 'selection-freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    feature_path = BASE / 'exploratory-features.csv'
    if hashlib.sha256(feature_path.read_bytes()).hexdigest() != freeze['feature_sha256']:
        raise ValueError('feature freeze mismatch')
    original_path = ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv'
    if hashlib.sha256(original_path.read_bytes()).hexdigest() != freeze['input_sha256']['original']:
        raise ValueError('original feature source changed')
    features = read_unique(feature_path)
    original = read_unique(original_path)
    labels = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv')
    if set(features) != set(labels):
        raise ValueError('label ID mismatch')
    for sid, row in features.items():
        row.update({key: original[sid][key] for key in ('judge_1_score', 'judge_2_score')})
    metrics = []
    indexed = {}
    for selection in freeze['selections']:
        pool = selection['pool']
        subset = {sid: row for sid, row in features.items()
                  if pool == 'all' or row['experiment_pool'] == pool}
        selected = {sid: {'sample_id': sid} for sid in selection['selected_ids']}
        if len(selected) != selection['budget']:
            raise ValueError('selection budget/duplicates mismatch')
        result = evaluate(subset, {sid: labels[sid] for sid in subset}, selected, 0.25, 0.10)
        metrics.append({'pool': pool, 'method': selection['method'], **result})
        indexed[(pool, selection['fraction'], selection['method'])] = set(selected)
    out = ROOT / 'research/artifacts/exploratory_compute_robustness_metrics.csv'
    with out.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    comparisons = []
    for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
        subset = {sid: row for sid, row in features.items()
                  if pool == 'all' or row['experiment_pool'] == pool}
        subset_labels = {sid: labels[sid] for sid in subset}
        for fraction in (0.05, 0.10, 0.20):
            for a, b in (('call_budget_atomic', 'call_budget_holistic'),
                         ('gemma_backend_discrepancy', 'qwen_backend_discrepancy')):
                result = bootstrap_differences(subset, subset_labels,
                    indexed[(pool, fraction, a)], indexed[(pool, fraction, b)],
                    threshold=0.25, replicates=2000, seed=6910)
                comparisons.append({'pool': pool, 'fraction': fraction,
                                    'method_a': a, 'method_b': b, **result})
                print(f'{pool} {fraction} {a} minus {b}: done', flush=True)
    receipt = {'analysis_status': freeze['analysis_status'],
               'selection_freeze_sha256': hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
               'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'comparisons': comparisons}
    with (ROOT / 'research/artifacts/exploratory_compute_robustness_bootstrap.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)


if __name__ == '__main__':
    main()
