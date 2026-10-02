"""Evaluate independently verified, previously frozen question-wording selections."""
import argparse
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
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=ROOT / 'Temp/question-generation-production-629825')
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'research/artifacts')
    args = parser.parse_args()
    outputs = [args.output_dir / ('exploratory_reworded_' + suffix)
               for suffix in ('metrics.csv', 'bootstrap.json')]
    if any(p.exists() for p in outputs):
        raise FileExistsError('refusing to overwrite prior results')
    subprocess.run([sys.executable, str(ROOT / 'scripts/verify_original_atomic_development_calibration.py')], check=True)
    subprocess.run([sys.executable, str(ROOT / 'scripts/verify_reworded_development_calibration.py'),
                    '--base', str(args.base)], check=True)
    # No test labels are opened until source hashes and all 108 rankings pass.
    subprocess.run([sys.executable, str(ROOT / 'scripts/verify_reworded_selections.py'),
                    '--base', str(args.base)], check=True)
    freeze_path = args.base / 'reworded-selection-freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    original = read_unique(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')
    label_path = ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv'
    labels = read_unique(label_path)
    if set(original) != set(labels):
        raise ValueError('label membership mismatch')
    metrics, comparisons = [], []
    for entry in freeze['selections']:
        ids = entry['pool_ids']
        subset = {sid: original[sid] for sid in ids}
        ys = {sid: labels[sid] for sid in ids}
        metadata = {k: v for k, v in entry.items() if k not in ('pool_ids', 'selected')}
        for method, selected in entry['selected'].items():
            result = evaluate(subset, ys, {sid: {'sample_id': sid} for sid in selected}, .25, .10)
            if result['budget'] != entry['budget']:
                raise ValueError('evaluated budget differs from frozen budget')
            metrics.append({**metadata, 'method': method, **result})
        comparisons.append(dict(**metadata, method_a='reworded', method_b='original',
                                **paired(subset, ys, set(entry['selected']['reworded']),
                                         set(entry['selected']['original']))))
    args.output_dir.mkdir(parents=True, exist_ok=True)
    with outputs[0].open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    receipt = dict(analysis_status=freeze['analysis_status'],
                   freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                   label_source_sha256=hashlib.sha256(label_path.read_bytes()).hexdigest(),
                   implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   multiple_comparison_adjustment='none; exploratory pointwise intervals',
                   comparisons=comparisons)
    with outputs[1].open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(dict(metric_rows=len(metrics), bootstrap_comparisons=len(comparisons),
                          replicates_each=2000)))


if __name__ == '__main__':
    main()
