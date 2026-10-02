"""Join frozen effects to upfront acquisition costs; no matched-time claim."""
import csv
import json
from build_resource_template_freeze import BASE, OLD, ROOT
from build_exploratory_selection_freeze import read
from summarize_exploratory_compute_cost import cost


def main():
    paths = {
        'alternative_qwen': OLD / 'test/qwen-alternative-holistic.json',
        'alternative_gemma': OLD / 'test/gemma-alternative-holistic.json',
        'verification_qwen': BASE / 'test/qwen-verification-holistic.json',
        'verification_gemma': BASE / 'test/gemma-verification-holistic.json',
        'original_atomic': ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json',
        'verification_atomic': BASE / 'test/qwen-verification-atomic.json',
    }
    indexed = {}
    for key, path in paths.items():
        artifact = json.loads(path.read_text(encoding='utf-8'))
        if artifact['failures']:
            raise ValueError('runtime failure in cost source')
        indexed[key] = {r['sample_id']: cost(r, 'atomic' in key) for r in artifact['results']}
    features = read(BASE / 'resource-features.csv')
    original = read(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')
    if any(set(v) != set(features) for v in indexed.values()):
        raise ValueError('cost ID mismatch')
    pairs = ('alternative_qwen', 'alternative_gemma')
    routes = {'original_disagreement': (), 'extra_holistic_2': pairs,
              'extra_holistic_4': pairs + ('verification_qwen', 'verification_gemma'),
              'original_atomic': ('original_atomic',), 'verification_atomic': ('verification_atomic',)}
    records, lookup = [], {}
    for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
        for scope in ('all_images', 'eligible_2_calls', 'eligible_4_calls'):
            minimum = {'all_images': 0, 'eligible_2_calls': 2, 'eligible_4_calls': 4}[scope]
            ids = [sid for sid, r in features.items() if (pool == 'all' or r['experiment_pool'] == pool)
                   and (minimum == 0 or (r['original_wrapper_available'] == 'True'
                                        and int(original[sid]['atomic_question_count']) >= minimum))]
            for route, components in routes.items():
                values = {metric: sum(indexed[k][sid][metric] for k in components for sid in ids)
                          for metric in ('calls', 'seconds', 'input_tokens')}
                record = dict(pool=pool, scope=scope, route=route, image_count=len(ids), **values)
                records.append(record)
                lookup[(pool, scope, route)] = record
    output = ROOT / 'research/artifacts'
    with (output / 'exploratory_resource_template_cost.csv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    mapping = {'original_disagreement': 'original_disagreement',
               'four_score_range_unrestricted': 'extra_holistic_2',
               'six_score_range_unrestricted': 'extra_holistic_4',
               'holistic_2_call_control': 'extra_holistic_2',
               'holistic_4_call_control': 'extra_holistic_4',
               'atomic_2_call_control': 'original_atomic',
               'atomic_4_call_control': 'original_atomic',
               'original_full_discrepancy': 'original_atomic',
               'original_wrapper_discrepancy': 'original_atomic',
               'verification_wrapper_discrepancy': 'verification_atomic'}
    with (output / 'exploratory_resource_template_metrics.csv').open(encoding='utf-8', newline='') as handle:
        metrics = list(csv.DictReader(handle))
    points = []
    for row in metrics:
        route = mapping[row['method']]
        full = lookup[(row['pool'], 'all_images', route)]
        points.append({**row, 'cost_route': route, 'upfront_incremental_calls': full['calls'],
                       'upfront_incremental_inference_seconds': full['seconds'],
                       'upfront_incremental_input_tokens': full['input_tokens']})
    with (output / 'exploratory_resource_template_cost_effect.csv').open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(points[0]))
        writer.writeheader()
        writer.writerows(points)
    print(json.dumps(dict(cost_rows=len(records), cost_effect_points=len(points),
                          accounting='upfront full-pool incremental visual inference; excludes shared original holistic, loading and question generation')))
    for row in records:
        if row['pool'] == 'all' and row['scope'] in ('all_images', 'eligible_4_calls'):
            print(json.dumps(row))


if __name__ == '__main__':
    main()
