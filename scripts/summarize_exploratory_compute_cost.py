"""Account measured per-image acquisition costs on identical eligible pools."""
import csv
import json
import math
from pathlib import Path
try:
    from .build_exploratory_selection_freeze import BASE, ROOT, read
except ImportError:
    from build_exploratory_selection_freeze import BASE, ROOT, read


def cost(row, atomic=False):
    calls = row['questions'] if atomic else [row]
    seconds = [q['inference_seconds'] for q in calls]
    tokens = [q['input_token_count'] for q in calls]
    if any(not math.isfinite(v) or v < 0 for v in seconds):
        raise ValueError('invalid measured time')
    if any(not isinstance(v, int) or v < 0 for v in tokens):
        raise ValueError('invalid token count')
    return {'calls': len(calls), 'seconds': sum(seconds), 'input_tokens': sum(tokens)}


def main():
    paths = {'extra_qwen': BASE / 'test/qwen-alternative-holistic.json',
             'extra_gemma': BASE / 'test/gemma-alternative-holistic.json',
             'qwen_atomic': ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json',
             'gemma_atomic': BASE / 'test/gemma-atomic.json'}
    artifacts = {k: json.loads(p.read_text(encoding='utf-8')) for k, p in paths.items()}
    indexed = {k: {r['sample_id']: cost(r, 'atomic' in k) for r in a['results']}
               for k, a in artifacts.items()}
    features = read(BASE / 'exploratory-features.csv')
    original = read(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')
    if any(set(v) != set(features) for v in indexed.values()):
        raise ValueError('cost source ID mismatch')
    records = []
    for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
        for scope in ('all_images', 'call_control_eligible', 'backend_common_available'):
            ids = [sid for sid, row in features.items()
                   if (pool == 'all' or row['experiment_pool'] == pool)
                   and (scope != 'call_control_eligible' or
                        (row['qwen_atomic_available'] == 'True' and int(original[sid]['atomic_question_count']) >= 2))
                   and (scope != 'backend_common_available' or
                        (row['qwen_atomic_available'] == 'True' and row['gemma_atomic_available'] == 'True'))]
            for route, components in (('extra_holistic_pair', ('extra_qwen', 'extra_gemma')),
                                       ('qwen_atomic', ('qwen_atomic',)), ('gemma_atomic', ('gemma_atomic',))):
                values = {metric: sum(indexed[k][sid][metric] for k in components for sid in ids)
                          for metric in ('calls', 'seconds', 'input_tokens')}
                records.append({'pool': pool, 'scope': scope, 'route': route,
                                'image_count': len(ids), **values})
    output = ROOT / 'research/artifacts/exploratory_measured_compute_cost.csv'
    with output.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    for record in records:
        if record['pool'] == 'all':
            print(json.dumps(record))


if __name__ == '__main__':
    main()
