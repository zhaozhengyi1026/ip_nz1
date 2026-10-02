"""Rebuild reworded-question development mapping without its fitting wrapper."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from atomic_availability import unavailable_reasons
from calibrate_automatic_features import fit_isotonic
from question_generation_channel import verify_mapping
from validate_reworded_questions import validate

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=ROOT / 'Temp/question-generation-production-629825')
    args = parser.parse_args()
    paths = dict(scoring=args.base / 'development/qwen-reworded-atomic.json',
                 questions=args.base / 'development/reworded-questions.json',
                 receipt=args.base / 'reworded-calibration.json',
                 manifest=ROOT / 'research/artifacts/evalmuse_replacement_development_400_manifest.csv',
                 labels=ROOT / 'research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv',
                 source=ROOT / 'research/artifacts/qwen3vl-atomic-claim-questions-replacement-final.json')
    scoring, questions, receipt = [json.loads(paths[k].read_text(encoding='utf-8')) for k in ('scoring', 'questions', 'receipt')]
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    expected_sources = dict(source_artifact_sha256=digest(paths['scoring']),
                            source_questions_sha256=digest(paths['questions']),
                            development_manifest_sha256=digest(paths['manifest']),
                            development_labels_sha256=digest(paths['labels']))
    if any(receipt.get(k) != v for k, v in expected_sources.items()):
        raise ValueError('calibration provenance mismatch')
    source_bytes = paths['source'].read_bytes()
    if questions['source_questions_sha256'] not in {hashlib.sha256(b).hexdigest() for b in (source_bytes, source_bytes.replace(b'\r\n', b'\n'))}:
        raise ValueError('original question source mismatch')
    validate(json.loads(source_bytes), questions, questions['source_questions_sha256'])
    verify_mapping(receipt, scoring, paths['questions'].read_bytes())
    def read(path):
        with path.open(encoding='utf-8-sig', newline='') as handle:
            return list(csv.DictReader(handle))
    manifest, labels = read(paths['manifest']), read(paths['labels'])
    ids = [r['sample_id'] for r in manifest]
    ys = {r['sample_id']: float(r['human_score_01']) for r in labels}
    if len(ids) != 400 or len(set(ids)) != 400 or len(labels) != 400 or set(ys) != set(ids) or [r['sample_id'] for r in scoring['results']] != ids or scoring['failures']:
        raise ValueError('development identity mismatch')
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in ys.values()):
        raise ValueError('invalid reference labels')
    available = [r for r in scoring['results'] if not unavailable_reasons(r)]
    xs = [r['atomic_mean_raw'] for r in available]
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in xs):
        raise ValueError('invalid available score')
    model = fit_isotonic(xs, [ys[r['sample_id']] for r in available])
    if receipt.get('test_labels_read') is not False or receipt.get('analysis_status') != 'exploratory_post_reveal_development_only' or receipt.get('calibration_method') != 'fixed_isotonic' or receipt['model'] != model or receipt['fit_rows'] != len(available) or receipt['unavailable_rows'] != 400-len(available):
        raise ValueError('development map rebuild mismatch')
    print(json.dumps(dict(valid=True, development_rows=400, fit_rows=len(available),
                          unavailable_rows=400-len(available), test_labels_read=False)))


if __name__ == '__main__':
    main()
