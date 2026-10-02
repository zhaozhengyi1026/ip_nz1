"""Evaluate frozen post-reveal prompt-exclusion sensitivity; never overwrite."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from bootstrap_exploratory_sensitivity import paired
from evaluate_audit_selection import evaluate, read_unique

ROOT = Path(__file__).resolve().parents[1]


def main():
    outputs = [ROOT / 'research/artifacts' / ('exploratory_prompt_similarity_' + suffix)
               for suffix in ('metrics.csv', 'bootstrap.json')]
    if any(path.exists() for path in outputs):
        raise FileExistsError('refusing to overwrite prior results')
    subprocess.run([sys.executable, str(ROOT / 'scripts/verify_prompt_similarity_selections.py')], check=True)
    freeze_path = ROOT / 'Temp/prompt-similarity-selection-freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    features = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')
    label_path = ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv'
    labels = read_unique(label_path)
    if set(features) != set(labels):
        raise ValueError('label membership mismatch')
    metrics, index = [], {}
    for entry in freeze['selections']:
        ids = entry['pool_ids']
        subset = {sid: features[sid] for sid in ids}
        ys = {sid: labels[sid] for sid in ids}
        result = evaluate(subset, ys, {sid: {'sample_id': sid} for sid in entry['selected_ids']}, .25, .10)
        if result['budget'] != entry['budget']:
            raise ValueError('frozen budget mismatch')
        metadata = {k: v for k, v in entry.items() if k not in ('pool_ids', 'selected_ids')}
        metrics.append({**metadata, **result})
        if entry['method'] != 'random':
            key = tuple(entry[k] for k in ('exclusion_rule', 'pool', 'fraction'))
            index.setdefault(key, {})[entry['method']] = entry
    comparisons = []
    for (rule, pool, fraction), methods in index.items():
        ids = methods['discrepancy']['pool_ids']
        subset, ys = {sid: features[sid] for sid in ids}, {sid: labels[sid] for sid in ids}
        for a, b in (('combined', 'discrepancy'), ('discrepancy', 'disagreement'), ('discrepancy', 'atomic_only')):
            comparisons.append(dict(exclusion_rule=rule, pool=pool, fraction=fraction,
                                    method_a=a, method_b=b,
                                    **paired(subset, ys, set(methods[a]['selected_ids']), set(methods[b]['selected_ids']))))
    if len(metrics) != 1890 or len(comparisons) != 54:
        raise ValueError('configuration coverage mismatch')
    with outputs[0].open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    receipt = dict(analysis_status=freeze['analysis_status'], original_split_modified=False,
                   freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                   label_source_sha256=hashlib.sha256(label_path.read_bytes()).hexdigest(),
                   implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   multiple_comparison_adjustment='none; exploratory pointwise intervals',
                   comparisons=comparisons)
    with outputs[1].open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(dict(metric_rows=len(metrics), bootstrap_comparisons=len(comparisons))))


if __name__ == '__main__':
    main()
