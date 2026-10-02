"""Freeze follow-up IDs without labels, using unchanged original selectors."""
import argparse
import csv
import json
import math
from pathlib import Path
try:
    from .freeze_test_audit_selections import METHODS, sha256
    from .select_for_audit import read_rows, select
    from .validate_automatic_features import validate_rows
except ImportError:
    from freeze_test_audit_selections import METHODS, sha256
    from select_for_audit import read_rows, select
    from validate_automatic_features import validate_rows

ROOT = Path(__file__).resolve().parents[1]


def freeze(features_path, manifest_path, application_path):
    sample_freeze = ROOT/'research/artifacts/fixed_pipeline_followup_sample_freeze.json'
    sample = json.loads(sample_freeze.read_text(encoding='utf-8'))
    if sample['manifest_sha256'] != sha256(manifest_path):
        raise ValueError('manifest differs from the pre-inference sample freeze')
    features = read_rows(features_path)
    if not validate_rows(features)['valid']:
        raise ValueError('invalid calibrated features')
    with manifest_path.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if any('label' in k.lower() or k.lower().startswith('human_') for k in reader.fieldnames):
            raise ValueError('label-bearing manifest forbidden')
        manifest = list(reader)
    indexed = {r['sample_id']: r for r in features}
    if len(manifest) != 2600 or len({r['sample_id'] for r in manifest}) != 2600:
        raise ValueError('expected 2600 unique manifest members')
    if set(indexed) != {r['sample_id'] for r in manifest}:
        raise ValueError('feature/manifest membership mismatch')
    groups = {}
    for row in manifest:
        feature = indexed[row['sample_id']]
        if any(feature[k] != row[k] for k in ('prompt_group', 'generator', 'img_path')):
            raise ValueError('feature identity mismatch')
        component = row['bootstrap_component']
        if not component.startswith('lexical_'):
            raise ValueError('missing lexical component')
        if groups.setdefault(row['prompt_group'], component) != component:
            raise ValueError('prompt spans components')
    application = json.loads(application_path.read_text(encoding='utf-8'))
    calibration = ROOT / 'research/artifacts/evalmuse_replacement_400_calibration_receipt.json'
    if (application.get('human_labels_read') is not False or application.get('rows') != 2600
        or application.get('application_type') != 'frozen_development_calibration_to_label_free_test'
        or application.get('output_sha256') != sha256(features_path)
        or application.get('input_sha256', {}).get('calibration_receipt') != sha256(calibration)):
        raise ValueError('original frozen calibration provenance required')
    selections = []
    for pool, size in (('all', 2600), ('followup_seen', 2500), ('followup_heldout', 100)):
        members = [r for r in manifest if pool == 'all' or r['experiment_pool'] == pool]
        if len(members) != size:
            raise ValueError('unexpected pool size')
        rows = [indexed[r['sample_id']] for r in members]
        for fraction in (.05, .10, .20):
            budget = math.ceil(size * fraction)
            for method, seed in [(m, 6910) for m in METHODS] + [('random', s) for s in range(6910, 7010)]:
                selections.append(dict(pool=pool, fraction=fraction, budget=budget, method=method,
                    seed=seed if method == 'random' else None,
                    selected_ids=[r['sample_id'] for r in select(rows, method, budget, seed, .25)]))
    implementation = ('scripts/freeze_followup_selections.py', 'scripts/select_for_audit.py',
        'scripts/bootstrap_followup_components.py', 'scripts/bootstrap_exploratory_sensitivity.py',
        'scripts/evaluate_audit_selection.py', 'scripts/evaluate_followup_selections.py',
        'scripts/verify_followup_rankings.py',
        'scripts/reveal_followup_labels.py',
        'research/fixed_pipeline_followup_protocol_v1.md')
    return dict(analysis_status='post_original_reveal_fixed_pipeline_followup', human_labels_read=False,
        combined_alpha=.25, cluster_unit='frozen_lexical_component',
        input_sha256=dict(features=sha256(features_path), manifest=sha256(manifest_path),
            application=sha256(application_path), calibration=sha256(calibration), sample_freeze=sha256(sample_freeze)),
        implementation_sha256={p:sha256(ROOT/p) for p in implementation}, selections=selections)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--features', type=Path, required=True)
    p.add_argument('--manifest', type=Path, required=True)
    p.add_argument('--calibration-application', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    a = p.parse_args()
    if a.output.exists():
        raise FileExistsError('selection freeze must not be overwritten')
    result = freeze(a.features, a.manifest, a.calibration_application)
    a.output.parent.mkdir(parents=True, exist_ok=True)
    with a.output.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(dict(selection_groups=len(result['selections']), human_labels_read=False)))


if __name__ == '__main__':
    main()
