"""Independently check every frozen selection's recall and error mass."""
import csv
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return list(csv.DictReader(handle))


def key(row):
    return (row['exclusion_rule'], row['pool'], float(row['fraction']), row['method'], int(row['seed']))


def main():
    base = ROOT / 'research/artifacts'
    freeze = json.loads((ROOT / 'Temp/prompt-similarity-selection-freeze.json').read_text(encoding='utf-8'))
    features = {r['sample_id']: r for r in read(base / 'evalmuse_test_2600_calibrated_automatic_features.csv')}
    labels = {r['sample_id']: float(r['human_score_01']) for r in read(base / 'evalmuse_test_2600_hidden_labels.csv')}
    rows = read(base / 'exploratory_prompt_similarity_metrics.csv')
    indexed = {key(r): r for r in rows}
    if len(rows) != 1890 or len(indexed) != 1890 or set(indexed) != {key(e) for e in freeze['selections']}:
        raise ValueError('metric coverage mismatch')
    for entry in freeze['selections']:
        row = indexed[key(entry)]
        ids, selected = entry['pool_ids'], set(entry['selected_ids'])
        errors = {sid: abs(float(features[sid]['audited_score']) - labels[sid]) for sid in ids}
        events = {sid for sid in ids if errors[sid] > .25}
        agreement, common = set(), set()
        for sid in ids:
            a, b = (float(features[sid][k]) - labels[sid] for k in ('judge_1_score', 'judge_2_score'))
            if abs(float(features[sid]['judge_1_score']) - float(features[sid]['judge_2_score'])) <= .1:
                agreement.add(sid)
                if abs(a) > .25 and abs(b) > .25 and a*b > 0:
                    common.add(sid)
        total, captured = sum(errors.values()), sum(errors[sid] for sid in selected)
        expected = dict(pool_size=len(ids), budget=len(selected), budget_fraction=len(selected)/len(ids),
                        error_threshold=.25, agreement_threshold=.1, error_events=len(events),
                        captured_error_events=len(events & selected), error_recall=len(events & selected)/len(events),
                        precision=len(events & selected)/len(selected), total_error_mass=total,
                        captured_error_mass=captured, captured_error_mass_fraction=captured/total,
                        unselected_mean_error=sum(errors[sid] for sid in ids if sid not in selected)/(len(ids)-len(selected)),
                        agreement_region_size=len(agreement), common_error_events=len(common),
                        captured_common_error_events=len(common & selected), common_error_recall=len(common & selected)/len(common))
        for field, value in expected.items():
            if not math.isclose(float(row[field]), value, rel_tol=1e-11, abs_tol=1e-11):
                raise ValueError(f'metric mismatch: {key(entry)} {field}')
    receipt = json.loads((base / 'exploratory_prompt_similarity_bootstrap.json').read_text(encoding='utf-8'))
    if len(receipt['comparisons']) != 54:
        raise ValueError('comparison coverage mismatch')
    for comparison in receipt['comparisons']:
        for metric, values in comparison['metrics'].items():
            a, b = [float(indexed[(comparison['exclusion_rule'], comparison['pool'], comparison['fraction'], comparison[k], 6910)][metric]) for k in ('method_a', 'method_b')]
            for field, expected in (('method_a', a), ('method_b', b), ('difference_a_minus_b', a-b)):
                if not math.isclose(values[field], expected, rel_tol=1e-11, abs_tol=1e-11):
                    raise ValueError('comparison observed value mismatch')
    print(json.dumps(dict(valid=True, metric_rows_verified=1890, observed_comparisons_verified=54,
                          bootstrap_intervals_independently_verified=False)))


if __name__ == '__main__':
    main()
