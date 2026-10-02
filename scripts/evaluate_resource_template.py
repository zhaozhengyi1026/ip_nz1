"""Evaluate immutable resource/template selections after provenance gates."""
import csv
import hashlib
import json
from build_resource_template_freeze import BASE, ROOT
from evaluate_audit_selection import evaluate, read_unique
from bootstrap_exploratory_sensitivity import paired
from verify_resource_template_freeze import main as verify_selection
from verify_resource_calibration import main as verify_calibration


def main():
    verify_calibration()
    verify_selection()
    freeze_path = BASE / 'resource-selection-freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    features = read_unique(BASE / 'resource-features.csv')
    original = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')
    labels = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv')
    if set(features) != set(labels):
        raise ValueError('label IDs mismatch')
    for sid, row in features.items():
        row.update({key: original[sid][key] for key in ('judge_1_score', 'judge_2_score')})
    metrics, indexed = [], {}
    for entry in freeze['selections']:
        pool = entry['pool']
        subset = {sid: r for sid, r in features.items() if pool == 'all' or r['experiment_pool'] == pool}
        selected = {sid: {'sample_id': sid} for sid in entry['selected_ids']}
        metrics.append(dict(pool=pool, method=entry['method'], fraction=entry['fraction'],
                            **evaluate(subset, {sid: labels[sid] for sid in subset}, selected, .25, .10)))
        indexed[(pool, entry['fraction'], entry['method'])] = set(selected)
    comparisons = []
    pairs = [('atomic_2_call_control', 'holistic_2_call_control'),
             ('atomic_4_call_control', 'holistic_4_call_control'),
             ('verification_wrapper_discrepancy', 'original_wrapper_discrepancy'),
             ('six_score_range_unrestricted', 'four_score_range_unrestricted')]
    for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
        subset = {sid: r for sid, r in features.items() if pool == 'all' or r['experiment_pool'] == pool}
        for fraction in (.05, .10, .20):
            for a, b in pairs:
                result = paired(subset, {sid: labels[sid] for sid in subset},
                                indexed[(pool, fraction, a)], indexed[(pool, fraction, b)])
                comparisons.append(dict(pool=pool, fraction=fraction, method_a=a, method_b=b, **result))
    output = ROOT / 'research/artifacts'
    with (output / 'exploratory_resource_template_metrics.csv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    receipt = dict(analysis_status=freeze['analysis_status'],
                   freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                   implementation_sha256=hashlib.sha256(__import__('pathlib').Path(__file__).read_bytes()).hexdigest(),
                   multiple_comparison_adjustment='none; exploratory pointwise intervals', comparisons=comparisons)
    with (output / 'exploratory_resource_template_bootstrap.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(dict(metrics=len(metrics), comparisons=len(comparisons), replicates_each=2000)))


if __name__ == '__main__':
    main()
