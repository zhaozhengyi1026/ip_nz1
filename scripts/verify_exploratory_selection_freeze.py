"""Independently verify supplemental input hashes, calibration and ranked IDs."""
import hashlib
import json
import math
from pathlib import Path
try:
    from .build_exploratory_selection_freeze import BASE, ROOT, read
    from .atomic_availability import unavailable_reasons
    from .calibrate_automatic_features import predict
    from .select_for_audit import select
except ImportError:
    from build_exploratory_selection_freeze import BASE, ROOT, read
    from atomic_availability import unavailable_reasons
    from calibrate_automatic_features import predict
    from select_for_audit import select


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def independently_derived(original, channels):
    first, second = float(original['judge_1_score']), float(original['judge_2_score'])
    target, disagreement = (first + second) / 2, abs(first - second)
    alternative = [float(channels[k]['calibrated_score']) for k in ('qwen_holistic', 'gemma_holistic')]
    four_range = max(first, second, *alternative) - min(first, second, *alternative)
    qavailable = channels['qwen_atomic']['available'] == 'True'
    gavailable = channels['gemma_atomic']['available'] == 'True'
    values = {'audited_score': target, 'original_disagreement': disagreement,
              'alternative_disagreement': abs(alternative[0] - alternative[1]),
              'four_score_range': four_range}
    for family in ('qwen', 'gemma'):
        values[family + '_backend_discrepancy'] = (
            abs(target - float(channels[family + '_atomic']['calibrated_score']))
            if qavailable and gavailable else disagreement)
    eligible = qavailable and int(original['atomic_question_count']) >= 2
    values['call_budget_holistic'] = four_range if eligible else disagreement
    values['call_budget_atomic'] = abs(target - float(original['atomic_score'])) if eligible else disagreement
    return values


def main():
    freeze = json.loads((BASE / 'selection-freeze.json').read_text(encoding='utf-8'))
    paths = {'original': ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
             'manifest': ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
             'qwen_holistic': BASE / 'qwen-test-calibrated.csv',
             'gemma_holistic': BASE / 'gemma-test-calibrated.csv',
             'qwen_atomic': BASE / 'qwen-atomic-test-calibrated.csv',
             'gemma_atomic': BASE / 'gemma-atomic-test-calibrated.csv'}
    if freeze['input_sha256'] != {k: digest(p) for k, p in paths.items()}:
        raise ValueError('frozen input hash mismatch')
    if freeze['feature_sha256'] != digest(BASE / 'exploratory-features.csv'):
        raise ValueError('frozen feature hash mismatch')
    verified_rows = 0
    for channel in ('qwen_holistic', 'gemma_holistic', 'qwen_atomic', 'gemma_atomic'):
        atomic = channel.endswith('atomic')
        family = channel.split('_')[0]
        stem = family + ('-atomic' if atomic else '')
        receipt = json.loads((BASE / (stem + '-calibration.json')).read_text(encoding='utf-8'))
        filename = family + ('-atomic.json' if atomic else '-alternative-holistic.json')
        dev_path = (ROOT / 'research/artifacts/qwen3vl-atomic-replacement-400-617736.json'
                    if channel == 'qwen_atomic' else BASE / 'development' / filename)
        test_path = (ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json'
                     if channel == 'qwen_atomic' else BASE / 'test' / filename)
        if receipt['source_artifact_sha256'] != digest(dev_path) or receipt['test_labels_read'] is not False:
            raise ValueError('development calibration provenance mismatch')
        dev = json.loads(dev_path.read_text(encoding='utf-8'))
        test = json.loads(test_path.read_text(encoding='utf-8'))
        if (dev['model_id'], dev['revision']) != (test['model_id'], test['revision']):
            raise ValueError('development/test model identity mismatch')
        rows = read(paths[channel])
        if len(test['results']) != len(rows) or len({r['sample_id'] for r in test['results']}) != len(rows):
            raise ValueError('test result count mismatch')
        for raw in test['results']:
            row = rows[raw['sample_id']]
            unavailable = bool(unavailable_reasons(raw)) if atomic else False
            if row['available'] != str(not unavailable):
                raise ValueError('availability mismatch')
            if unavailable:
                if row['raw_score'] or row['calibrated_score']:
                    raise ValueError('unavailable score imputed')
            else:
                value = raw['atomic_mean_raw'] if atomic else raw['normalized_yes_probability']
                expected = predict(receipt['model'], value)
                if abs(float(row['raw_score']) - value) > 1e-12 or abs(float(row['calibrated_score']) - expected) > 1e-12:
                    raise ValueError('calibrated channel score mismatch')
            verified_rows += 1
    features = read(BASE / 'exploratory-features.csv')
    original = read(paths['original'])
    manifest = read(paths['manifest'])
    if set(features) != set(manifest):
        raise ValueError('feature ID mismatch')
    channel_rows = {k: read(paths[k]) for k in ('qwen_holistic', 'gemma_holistic', 'qwen_atomic', 'gemma_atomic')}
    for sid, feature in features.items():
        if any(feature[k] != manifest[sid][k] for k in ('prompt_group', 'experiment_pool')):
            raise ValueError('derived feature manifest identity mismatch')
        expected = independently_derived(original[sid], {k: rows[sid] for k, rows in channel_rows.items()})
        for field, value in expected.items():
            actual = float(feature[field])
            if not math.isfinite(actual) or abs(actual - value) > 1e-12:
                raise ValueError(f'derived feature mismatch: {field}')
        for family in ('qwen', 'gemma'):
            if feature[family + '_atomic_available'] != channel_rows[family + '_atomic'][sid]['available']:
                raise ValueError('derived availability mismatch')
    keys = set()
    for entry in freeze['selections']:
        key = entry['pool'], entry['fraction'], entry['method']
        if key in keys:
            raise ValueError('duplicate selection group')
        keys.add(key)
        rows = [row for row in features.values() if entry['pool'] == 'all' or row['experiment_pool'] == entry['pool']]
        budget = math.ceil(len(rows) * entry['fraction'])
        if entry['method'] == 'original_full_discrepancy':
            ranked = select([original[r['sample_id']] for r in rows], 'discrepancy', budget, seed=6910, alpha=.25)
        else:
            ranked = sorted(rows, key=lambda row: (-float(row[entry['method']]), row['sample_id']))[:budget]
        if entry['budget'] != budget or entry['selected_ids'] != [row['sample_id'] for row in ranked]:
            raise ValueError('ranked selection IDs mismatch')
    if len(keys) != 72:
        raise ValueError('missing selection groups')
    print(json.dumps({'valid': True, 'calibrated_rows_verified': verified_rows,
                      'derived_feature_rows_verified': len(features),
                      'ranked_selection_groups_verified': len(keys), 'human_labels_read': False}))


if __name__ == '__main__':
    main()
