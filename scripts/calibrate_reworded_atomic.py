"""Fit/apply generation-bound isotonic maps; only fit reads development labels."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
try:
    from .atomic_availability import unavailable_reasons
    from .calibrate_automatic_features import fit_isotonic, predict
    from .question_generation_channel import channel, verify_mapping
except ImportError:
    from atomic_availability import unavailable_reasons
    from calibrate_automatic_features import fit_isotonic, predict
    from question_generation_channel import channel, verify_mapping

ROOT = Path(__file__).resolve().parents[1]


def fit(scoring, questions, manifest, labels):
    bound = channel(scoring, questions)
    ids = [r['sample_id'] for r in manifest]
    by_id = {r['sample_id']: float(r['human_score_01']) for r in labels}
    if len(ids) != 400 or len(set(ids)) != 400 or len(labels) != 400 or set(by_id) != set(ids):
        raise ValueError('fixed development identities required')
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in by_id.values()):
        raise ValueError('invalid development label, including unavailable rows')
    if scoring['failures'] or [r['sample_id'] for r in scoring['results']] != ids:
        raise ValueError('complete successful development output required')
    xs, ys = [], []
    for row in scoring['results']:
        if unavailable_reasons(row):
            continue
        x, y = row['atomic_mean_raw'], by_id[row['sample_id']]
        if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in (x, y)):
            raise ValueError('invalid available calibration value')
        xs.append(x)
        ys.append(y)
    if not xs:
        raise ValueError('empty available development pool')
    return dict(analysis_status='exploratory_post_reveal_development_only', test_labels_read=False,
                question_generation_channel=bound, calibration_method='fixed_isotonic',
                fit_rows=len(xs), unavailable_rows=400-len(xs), model=fit_isotonic(xs, ys))


def apply(scoring, questions, receipt):
    verify_mapping(receipt, scoring, questions)
    if receipt.get('test_labels_read') is not False or receipt.get('analysis_status') != 'exploratory_post_reveal_development_only' or receipt.get('calibration_method') != 'fixed_isotonic':
        raise ValueError('invalid development-only mapping')
    if scoring['failures']:
        raise ValueError('runtime failures require review')
    rows = []
    for result in scoring['results']:
        missing = bool(unavailable_reasons(result))
        value = result['atomic_mean_raw']
        if not missing and (type(value) not in (int, float) or not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError('invalid available score')
        rows.append(dict(sample_id=result['sample_id'], available=not missing,
                         raw_score='' if missing else value,
                         calibrated_score='' if missing else predict(receipt['model'], value)))
    if not rows or len({r['sample_id'] for r in rows}) != len(rows):
        raise ValueError('empty or duplicate scored IDs')
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('mode', choices=('fit', 'apply'))
    parser.add_argument('--artifact', type=Path, required=True)
    parser.add_argument('--questions', type=Path, required=True)
    parser.add_argument('--calibration', type=Path)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    scoring = json.loads(args.artifact.read_text(encoding='utf-8'))
    questions = args.questions.read_bytes()
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    if args.mode == 'fit':
        manifest = ROOT / 'research/artifacts/evalmuse_replacement_development_400_manifest.csv'
        labels = ROOT / 'research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv'
        def read(path):
            with path.open(encoding='utf-8-sig', newline='') as handle:
                return list(csv.DictReader(handle))
        receipt = fit(scoring, questions, read(manifest), read(labels))
        receipt.update(source_artifact_sha256=digest(args.artifact), source_questions_sha256=digest(args.questions),
                       development_manifest_sha256=digest(manifest), development_labels_sha256=digest(labels))
        with args.output.open('x', encoding='utf-8') as handle:
            json.dump(receipt, handle, indent=2)
        print(json.dumps(dict(fit_rows=receipt['fit_rows'], unavailable=receipt['unavailable_rows'], test_labels_read=False)))
    else:
        if not args.calibration:
            raise ValueError('--calibration required for apply')
        rows = apply(scoring, questions, json.loads(args.calibration.read_text(encoding='utf-8')))
        with args.output.open('x', encoding='utf-8', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        print(json.dumps(dict(rows=len(rows), human_labels_read=False, output_sha256=digest(args.output))))


if __name__ == '__main__':
    main()
