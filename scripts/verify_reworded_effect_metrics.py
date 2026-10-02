"""Independently reconstruct every reworded-effect point metric, not bootstrap CIs."""
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    freeze_path = ROOT / 'Temp/question-generation-production-629825/reworded-selection-freeze.json'
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    labels_path = ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv'
    features = {r['sample_id']: r for r in read(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')}
    labels = {r['sample_id']: r for r in read(labels_path)}
    if len(features) != 2600 or set(features) != set(labels):
        raise ValueError('full test membership mismatch')
    rows = read(ROOT / 'research/artifacts/exploratory_reworded_metrics.csv')
    key = lambda r: (float(r['threshold']), r['calibration'], r['pool'], r['scope'], float(r['fraction']))
    indexed = {(*key(r), r['method']): r for r in rows}
    bootstrap = json.loads((ROOT / 'research/artifacts/exploratory_reworded_bootstrap.json').read_text(encoding='utf-8'))
    if bootstrap['freeze_sha256'] != hashlib.sha256(freeze_path.read_bytes()).hexdigest() or bootstrap['label_source_sha256'] != hashlib.sha256(labels_path.read_bytes()).hexdigest():
        raise ValueError('effect provenance mismatch')
    comparisons = {key(r): r for r in bootstrap['comparisons']}
    if len(indexed) != len(rows) or len(rows) != 216 or len(comparisons) != 108:
        raise ValueError('duplicate or incomplete metric coverage')
    required = set()
    for entry in freeze['selections']:
        ids = entry['pool_ids']
        errors = {sid: abs(float(features[sid]['audited_score'])-float(labels[sid]['human_score_01'])) for sid in ids}
        if any(not math.isfinite(v) for v in errors.values()):
            raise ValueError('nonfinite error')
        events = {sid for sid in ids if errors[sid] > .25}
        agreement, common = set(), set()
        for sid in ids:
            first, second = [float(features[sid][k]) for k in ('judge_1_score', 'judge_2_score')]
            y = float(labels[sid]['human_score_01'])
            if abs(first-second) <= .1:
                agreement.add(sid)
                if abs(first-y) > .25 and abs(second-y) > .25 and (first-y)*(second-y) > 0:
                    common.add(sid)
        divide = lambda a, b: a/b if b else None
        values = {}
        for method, selected in entry['selected'].items():
            selected = set(selected)
            remaining = set(ids)-selected
            total, captured = sum(errors.values()), sum(errors[sid] for sid in selected)
            expected = dict(pool_size=len(ids), budget=len(selected), budget_fraction=len(selected)/len(ids),
                            error_threshold=.25, error_events=len(events), captured_error_events=len(events & selected),
                            error_recall=divide(len(events & selected), len(events)), precision=divide(len(events & selected),len(selected)),
                            total_error_mass=total, captured_error_mass=captured, captured_error_mass_fraction=divide(captured,total),
                            unselected_mean_error=divide(sum(errors[sid] for sid in remaining),len(remaining)),
                            agreement_threshold=.1, agreement_region_size=len(agreement), common_error_events=len(common),
                            captured_common_error_events=len(common & selected), common_error_recall=divide(len(common & selected),len(common)))
            metric_key = (*key(entry), method)
            required.add(metric_key)
            row = indexed[metric_key]
            if int(row['union_unavailable_count']) != entry['union_unavailable_count']:
                raise ValueError('missingness count mismatch')
            for field, value in expected.items():
                actual = None if row[field] == '' else float(row[field])
                if (value is None) != (actual is None) or value is not None and not math.isclose(value,actual,rel_tol=0,abs_tol=1e-9):
                    raise ValueError('point metric mismatch: ' + field)
            values[method] = expected
        comparison = comparisons[key(entry)]
        if comparison['method_a'] != 'reworded' or comparison['method_b'] != 'original' or comparison['seed'] != 6910 or comparison['replicates'] != 2000:
            raise ValueError('comparison direction or bootstrap settings mismatch')
        for field in ('error_recall','precision','captured_error_mass_fraction'):
            a, b = values['reworded'][field], values['original'][field]
            for name, expected in (('method_a',a),('method_b',b),('difference_a_minus_b',a-b)):
                if not math.isclose(comparison['metrics'][field][name],expected,rel_tol=0,abs_tol=1e-9):
                    raise ValueError('bootstrap observed effect mismatch')
    if set(indexed) != required or set(comparisons) != {k[:-1] for k in required}:
        raise ValueError('configuration coverage mismatch')
    print(json.dumps(dict(valid=True, point_metric_rows_verified=216, observed_comparisons_verified=108,
                          bootstrap_intervals_independently_recomputed=False)))


if __name__ == '__main__':
    main()
