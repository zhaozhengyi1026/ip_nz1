"""Fixed-human-budget development endpoints, not equal-compute confirmation."""
import argparse
import json
from pathlib import Path

from evaluate_audit_selection import read_unique, evaluate
from matched_resource_bootstrap import Context
from run_genai_cost_pilot import sha, FREEZE

LABELS = Path('data/human_reviews/genai_development_20261005/labels.csv')
CONTRASTS = (('L', 'D'), ('combined_atomic', 'L'), ('combined_atomic', 'combined_extra'), ('L', 'E'))


def evaluate_pool(features, labels, selections):
    context = Context(features, labels, replicates=2000, seed=6910, threshold=.25)
    cells = []
    for fraction in (.05, .10, .20):
        chosen = selections[str(fraction)]
        budget = int(len(features) * fraction + .5)
        expected_methods = {'D', 'L', 'E', 'combined_atomic', 'combined_extra'}
        if set(chosen) != expected_methods or any(len(ids) != budget for ids in chosen.values()):
            raise ValueError('fixed selection methods/budget mismatch')
        for method, ids in chosen.items():
            expected = sorted(features, key=lambda key: (-float(features[key][method]), key))[:budget]
            if ids != expected:
                raise ValueError('fixed rankings differ')
        observed, sampled = context.selections(chosen)
        endpoints = {method: evaluate(features, labels, {key: {} for key in ids}, .25, .10)
                     for method, ids in chosen.items()}
        contrasts = {first+' minus '+second: context.contrast(observed, sampled, first, second)
                     for first, second in CONTRASTS}
        cells.append(dict(human_fraction=fraction, budget=budget, endpoints=endpoints, contrasts=contrasts))
    return cells


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--signals-dir', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('no overwrite')
    receipt = json.loads((args.signals_dir/'receipt.json').read_text())
    if (receipt['human_labels_read'] is not False or receipt['Q_refitted'] is not False
            or receipt['source_sha256'] != sha('scripts/build_genai_pilot_signals.py')
            or receipt['runtime_freeze_sha256'] != sha(FREEZE)):
        raise ValueError('current label-free signals provenance required')
    for name, field in (('signals.csv', 'signals_sha256'), ('selections.json', 'selections_sha256')):
        if sha(args.signals_dir/name) != receipt[field]:
            raise ValueError('fixed signals/selections changed')
    normalization = json.loads(Path('research/artifacts/genai_development_reference_normalization_2026-10-05.json').read_text())
    if sha(LABELS) != normalization['private_labels_sha256']:
        raise ValueError('fixed development references changed')
    signals = read_unique(args.signals_dir/'signals.csv')
    manifest = read_unique(Path('research/artifacts/genai_cost_pilot_manifest_2026-10-05.csv'))
    if sha('research/artifacts/genai_cost_pilot_manifest_2026-10-05.csv') != receipt['manifest_sha256']:
        raise ValueError('evaluated manifest changed after signal construction')
    if signals.keys() != manifest.keys() or len(signals) != 384:
        raise ValueError('full fixed 384-image pilot only; no canary inference')
    all_labels = read_unique(LABELS)
    labels = {key: all_labels[key] for key in signals}
    for key, row in signals.items():
        for field in ('prompt_group', 'generator'):
            if row[field] != manifest[key][field] or row[field] != labels[key][field]:
                raise ValueError('label/manifest identity mismatch')
        row['audited_score'] = row['Q']
    if len({row['prompt_group'] for row in signals.values()}) != 64:
        raise ValueError('64 fixed prompt clusters required')
    chosen = json.loads((args.signals_dir/'selections.json').read_text())
    cells = evaluate_pool(signals, labels, chosen)
    primary = next(cell for cell in cells if cell['human_fraction'] == .1)
    errors = {key for key in signals if abs(float(signals[key]['Q'])-float(labels[key]['human_score_01'])) > .25}
    unavailable = {key for key in signals if signals[key]['atomic_available'] == 'False'}
    paired = {}
    for first, second in CONTRASTS:
        a, b = set(chosen['0.1'][first]), set(chosen['0.1'][second])
        paired[first+' minus '+second] = dict(selected_only_a=len(a-b), selected_only_b=len(b-a),
                                             errors_only_a=len((a-b)&errors), errors_only_b=len((b-a)&errors))
    report = dict(status='development_descriptive_not_confirmation', images=384, clusters=64,
                  original_Q_unchanged=True, compute_cost_matched=False,
                  primary_human_fraction=.1, error_events=len(errors),
                  unavailable_images=len(unavailable), unavailable_error_events=len(unavailable&errors),
                  all_budget_cells=cells, primary=primary, paired_10pct_counts=paired,
                  bootstrap_fixed_lists_not_reselected=True, bootstrap_multiple_testing_adjusted=False,
                  reserve_labels_read=False, human_development_labels_read=True,
                  selection_receipt_sha256=sha(args.signals_dir/'receipt.json'), labels_sha256=sha(LABELS),
                  source_sha256=sha(Path(__file__)), bootstrap_source_sha256=sha('scripts/matched_resource_bootstrap.py'),
                  analysis_boundary_sha256=sha('research/genai_cost_pilot_analysis_boundary_2026-10-05.md'))
    with args.output.open('x',encoding='utf-8',newline='\n') as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps(dict(error_events=len(errors), paired_10pct_counts=paired, primary=primary)))


if __name__ == '__main__':
    main()
