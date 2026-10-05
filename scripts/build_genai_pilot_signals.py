"""Build fixed calibrated development signals and selections without labels."""
import argparse
import csv
import json
from pathlib import Path

from build_raw_automatic_features import build_rows
from apply_frozen_calibration import apply_models
from calibrate_automatic_features import predict
from run_genai_cost_pilot import FREEZE, commands, sha

CALIBRATION = Path('research/artifacts/evalmuse_replacement_400_calibration_receipt.json')
EXTRA_FREEZE = Path('research/artifacts/expanded_vlm_stage_freeze_2026-10-03.json')


def select(signals, fraction):
    budget = int(len(signals) * fraction + .5)
    return {field: [row['sample_id'] for row in sorted(signals, key=lambda row: (-row[field], row['sample_id']))[:budget]]
            for field in ('D', 'L', 'E', 'combined_atomic', 'combined_extra')}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--measurement', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    measurement = json.loads(args.measurement.read_text())
    if (measurement['status'] != 'same_input_development_cost_measurements_validated'
            or measurement['source_sha256'] != sha('scripts/summarize_genai_cost_pilot.py')
            or measurement['runtime_freeze_sha256'] != sha(FREEZE)
            or measurement['human_rating_values_read'] is not False):
        raise ValueError('matching actual measurement gate required')
    paths = {str(path.relative_to(args.run)): path for path in args.run.rglob('*') if path.is_file()}
    if paths.keys() != measurement['input_sha256'].keys():
        raise ValueError('validated run file set changed')
    for name, path in paths.items():
        if sha(path) != measurement['input_sha256'][name]:
            raise ValueError('validated artifact changed')
    if sha(CALIBRATION) != '7b7184df35d9ba5809eff07e009470683420afdf653440fd0e8711b33c3e019f':
        raise ValueError('original calibration changed')
    if sha(EXTRA_FREEZE) != 'dedb32ed6466a262d55ac70e63e4d543181ee024aff83c83b18703f53f4572f0':
        raise ValueError('extra calibration changed')
    command = commands(measurement['smoke'])[0]
    manifest = Path(command[command.index('--manifest') + 1])
    freeze = json.loads(FREEZE.read_text(encoding='utf-8'))
    expected_manifest = freeze['smoke_manifest_sha256'] if measurement['smoke'] else freeze['manifest_sha256']
    if sha(manifest) != expected_manifest:
        raise ValueError('frozen manifest changed after measurement validation')
    with manifest.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    load = lambda name: json.loads((args.run / name).read_text(encoding='utf-8'))
    # The old raw writer's mandatory repeat/batch receipt is NOT forged.
    # Its row-construction function is reused after the new timing-run gate.
    raw = build_rows(rows, load('qwen-holistic.json'), load('gemma-holistic.json'), load('qwen-atomic.json'))
    base = apply_models(raw, json.loads(CALIBRATION.read_text())['calibration']['models'])
    extra_artifact = load('extra-holistic.json')
    if extra_artifact['failures']:
        raise ValueError('partial extra failures require explicit analysis before feature publication')
    extra = {row['sample_id']: row for row in extra_artifact['results']}
    extra_model = json.loads(EXTRA_FREEZE.read_text())['models']['qwen38']['calibrator']
    signals = []
    for row in base:
        available = row['atomic_failure'] == 'false'
        q, d = row['audited_score'], row['disagreement']
        e = abs(q - predict(extra_model, extra[row['sample_id']]['normalized_yes_probability']))
        l = row['discrepancy'] if available else d
        signals.append(dict(sample_id=row['sample_id'], prompt_group=row['prompt_group'], generator=row['generator'],
                            judge_1_score=row['judge_1_score'], judge_2_score=row['judge_2_score'],
                            Q=q, D=d, L=l, E=e, combined_atomic=.25*d+.75*l, combined_extra=.25*d+.75*e,
                            atomic_available=available, atomic_coverage_pass=row['atomic_question_coverage_pass']))
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / 'signals.csv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(signals[0]), lineterminator='\n')
        writer.writeheader(); writer.writerows(signals)
    selections = {str(fraction): select(signals, fraction) for fraction in (.05, .10, .20)}
    with (args.output / 'selections.json').open('x') as handle:
        json.dump(selections, handle, indent=2)
    receipt = dict(rows=len(signals), human_labels_read=False, Q_refitted=False,
                   runtime_freeze_sha256=sha(FREEZE), manifest_sha256=sha(manifest),
                   compute_cost_matched=False, scope='development full signals at fixed human budgets',
                   atomic_available_rows=sum(row['atomic_available'] for row in signals),
                   atomic_incomplete_coverage_rows=sum(row['atomic_available'] and row['atomic_coverage_pass']=='false' for row in signals),
                   measurement_sha256=sha(args.measurement), calibration_sha256=sha(CALIBRATION),
                   extra_freeze_sha256=sha(EXTRA_FREEZE), source_sha256=sha(Path(__file__)),
                   signals_sha256=sha(args.output/'signals.csv'), selections_sha256=sha(args.output/'selections.json'))
    with (args.output / 'receipt.json').open('x') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
