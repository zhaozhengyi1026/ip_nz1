"""Verify frozen IDs before opening follow-up labels; never refit or rerank."""
import argparse
import csv
import json
from pathlib import Path
try:
    from .freeze_followup_selections import freeze, sha256
    from .evaluate_audit_selection import read_unique, evaluate
    from .bootstrap_followup_components import paired_components
    from .verify_followup_rankings import verify_rankings
except ImportError:
    from freeze_followup_selections import freeze, sha256
    from evaluate_audit_selection import read_unique, evaluate
    from bootstrap_followup_components import paired_components
    from verify_followup_rankings import verify_rankings


def verify(freeze_path, features, manifest, application):
    saved = json.loads(freeze_path.read_text(encoding='utf-8'))
    if saved != freeze(features, manifest, application):
        raise ValueError('selection/source freeze mismatch; labels must remain unopened')
    with manifest.open(encoding='utf-8-sig', newline='') as handle:
        verify_rankings(saved, read_unique(features), list(csv.DictReader(handle)))
    return saved


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('freeze', 'features', 'manifest', 'calibration-application', 'labels', 'output-dir'):
        p.add_argument('--'+name, type=Path, required=True)
    a = p.parse_args()
    if a.output_dir.exists():
        raise FileExistsError('use a fresh analysis directory')
    saved = verify(a.freeze, a.features, a.manifest, a.calibration_application)
    features, manifest = read_unique(a.features), read_unique(a.manifest)
    # This is the first label-file read, strictly after the complete freeze gate.
    labels = read_unique(a.labels)
    if set(labels) != set(features):
        raise ValueError('exact follow-up label membership required')
    metrics, indexed = [], {}
    for entry in saved['selections']:
        pool = {sid:r for sid,r in features.items() if entry['pool'] == 'all'
            or manifest[sid]['experiment_pool'] == entry['pool']}
        selection = {sid:dict(sample_id=sid) for sid in entry['selected_ids']}
        for threshold in (.25, .125, .20):
            for agreement in (.10, .05, .20):
                result = evaluate(pool, {sid:labels[sid] for sid in pool}, selection, threshold, agreement)
                metrics.append({k:v for k,v in entry.items() if k != 'selected_ids'} | result)
        indexed[(entry['pool'], entry['fraction'], entry['method'], entry['seed'])] = set(selection)
    comparisons = []
    for pool_name in ('all', 'followup_seen', 'followup_heldout'):
        pool = {sid:r for sid,r in features.items() if pool_name == 'all'
            or manifest[sid]['experiment_pool'] == pool_name}
        for fraction in (.05, .10, .20):
            for first, second in (('combined','discrepancy'), ('discrepancy','disagreement')):
                comparisons.append(dict(pool=pool_name, fraction=fraction, method_a=first, method_b=second,
                    **paired_components(pool, {sid:labels[sid] for sid in pool},
                        {sid:manifest[sid] for sid in pool},
                        indexed[(pool_name,fraction,first,None)], indexed[(pool_name,fraction,second,None)])))
    a.output_dir.mkdir(parents=True)
    with (a.output_dir/'metrics.csv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(metrics[0]))
        writer.writeheader()
        writer.writerows(metrics)
    with (a.output_dir/'bootstrap.json').open('x', encoding='utf-8') as handle:
        json.dump(dict(analysis_status=saved['analysis_status'], selection_freeze_sha256=sha256(a.freeze),
            label_sha256=sha256(a.labels), comparisons=comparisons,
            limitations='Post-original-reveal follow-up; pointwise intervals, not semantic isolation certification.'),
            handle, indent=2)


if __name__ == '__main__':
    main()
