"""Post-hoc component diagnostic on frozen IDs; never changes primary contrasts."""
import argparse
import json
from pathlib import Path
from evaluate_audit_selection import read_unique
from freeze_matched_resource_selections import digest
from evaluate_matched_resource_selections import verify_rankings, POOLS
from matched_resource_bootstrap import Context


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    root = Path('research/artifacts')
    selection = root / 'matched_resource_selection_freeze_2026-10-04.json'
    feature = root / 'evalmuse_test_2600_calibrated_automatic_features.csv'
    label = root / 'evalmuse_test_2600_hidden_labels.csv'
    manifest_path = root / 'evalmuse_test_2600_manifest.csv'
    freeze = json.loads(selection.read_text(encoding='utf-8'))
    features, labels, manifest = map(read_unique, (feature, label, manifest_path))
    verify_rankings(freeze, features, manifest)
    contexts = {}
    for pool in POOLS:
        ids = [k for k in features if pool == 'all' or manifest[k]['experiment_pool'] == pool]
        contexts[pool] = Context({k: features[k] for k in ids}, {k: labels[k] for k in ids})
    cells = []
    for cell in freeze['selections']:
        context = contexts[cell['pool']]
        observed, sampled = context.selections(cell['methods'])
        cells.append({k: cell[k] for k in ('config', 'pool', 'human_fraction', 'budget')} | {
            'combined_atomic_minus_atomic_discrepancy': context.contrast(
                observed, sampled, 'combined_atomic', 'atomic_discrepancy')})
    report = dict(status='post_hoc_component_diagnostic_not_new_primary',
                  original_selections_unchanged=True, multiplicity_adjusted=False,
                  input_sha256={p.name: digest(p) for p in (selection, feature, label, manifest_path)},
                  source_sha256=digest(Path(__file__)),
                  bootstrap_source_sha256=digest(Path('scripts/matched_resource_bootstrap.py')),
                  all_54_cells=cells)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, indent=2)
    primary = next(c for c in cells if (c['config'], c['pool'], c['human_fraction']) == ('hot/1', 'all', .1))
    print(json.dumps(primary))


if __name__ == '__main__':
    main()
