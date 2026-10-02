"""Independently refit the original-question exploratory development isotonic map."""
import csv
import hashlib
import json
import math
from pathlib import Path
from atomic_availability import unavailable_reasons
from calibrate_automatic_features import fit_isotonic

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = dict(source_artifact_sha256=ROOT / 'research/artifacts/qwen3vl-atomic-replacement-400-617736.json',
                 development_manifest_sha256=ROOT / 'research/artifacts/evalmuse_replacement_development_400_manifest.csv',
                 development_labels_sha256=ROOT / 'research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv')
    receipt = json.loads((ROOT / 'Temp/exploratory-production-627809/qwen-atomic-calibration.json').read_text(encoding='utf-8'))
    if any(receipt.get(k) != hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()):
        raise ValueError('original calibration source mismatch')
    scoring = json.loads(paths['source_artifact_sha256'].read_text(encoding='utf-8'))
    def read(path):
        with path.open(encoding='utf-8-sig', newline='') as handle:
            return list(csv.DictReader(handle))
    manifest = read(paths['development_manifest_sha256'])
    labels = read(paths['development_labels_sha256'])
    ids = [r['sample_id'] for r in manifest]
    ys = {r['sample_id']: float(r['human_score_01']) for r in labels}
    if len(ids) != 400 or len(set(ids)) != 400 or len(labels) != 400 or set(ys) != set(ids):
        raise ValueError('development reference membership mismatch')
    if scoring['failures'] or [r['sample_id'] for r in scoring['results']] != ids:
        raise ValueError('development scoring membership mismatch')
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in ys.values()):
        raise ValueError('invalid development labels')
    available = [r for r in scoring['results'] if not unavailable_reasons(r)]
    xs = [r['atomic_mean_raw'] for r in available]
    if any(not math.isfinite(v) or not 0 <= v <= 1 for v in xs):
        raise ValueError('invalid available score')
    model = fit_isotonic(xs, [ys[r['sample_id']] for r in available])
    if (receipt.get('test_labels_read') is not False
            or receipt.get('analysis_status') != 'exploratory_post_reveal_development_only'
            or receipt.get('calibration_method') != 'fixed_isotonic'
            or receipt['model'] != model or receipt['fit_rows'] != len(available)
            or receipt['unavailable_rows'] != 400 - len(available)):
        raise ValueError('original development map rebuild mismatch')
    print(json.dumps(dict(valid=True, development_rows=400, fit_rows=len(available),
                          unavailable_rows=400-len(available), test_labels_read=False)))


if __name__ == '__main__':
    main()
