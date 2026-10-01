"""Independently rebuild sensitivity pools and ranked selections without labels."""
import hashlib
import json
import math
try:
    from .build_exploratory_selection_freeze import BASE, ROOT, read
    from .atomic_availability import paired_unavailable_ids
    from .calibrate_automatic_features import predict
except ImportError:
    from build_exploratory_selection_freeze import BASE, ROOT, read
    from atomic_availability import paired_unavailable_ids
    from calibrate_automatic_features import predict


def main():
    sources = {'qwen': ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json',
               'gemma': BASE / 'test/gemma-atomic.json',
               'qmap': BASE / 'qwen-atomic-calibration.json',
               'gmap': BASE / 'gemma-atomic-calibration.json',
               'original': ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
               'manifest': ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv'}
    freeze = json.loads((BASE / 'backend-sensitivity-freeze.json').read_text(encoding='utf-8'))
    if freeze['source_sha256'] != {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in sources.items()}:
        raise ValueError('sensitivity input hash mismatch')
    original, manifest = read(sources['original']), read(sources['manifest'])
    data = {k: json.loads(p.read_text(encoding='utf-8')) for k, p in sources.items() if k not in ('original', 'manifest')}
    raw = {family: {r['sample_id']: r for r in data[family]['results']} for family in ('qwen', 'gemma')}
    unavailable = {t: paired_unavailable_ids(data['qwen']['results'], data['gemma']['results'], t) for t in (.1, .5, .9)}
    seen = set()
    for entry in freeze['selections']:
        threshold, calibration, scope = entry['threshold'], entry['calibration'], entry['scope']
        key = threshold, calibration, entry['pool'], scope, entry['fraction']
        if key in seen or threshold not in unavailable or calibration not in ('identity', 'isotonic'):
            raise ValueError('invalid or duplicate sensitivity configuration')
        seen.add(key)
        ids = [sid for sid in original if entry['pool'] == 'all' or manifest[sid]['experiment_pool'] == entry['pool']]
        if entry['union_unavailable_count'] != len(set(ids) & unavailable[threshold]):
            raise ValueError('missingness count mismatch')
        if scope == 'common_available_only':
            ids = [sid for sid in ids if sid not in unavailable[threshold]]
        elif scope != 'with_shared_fallback':
            raise ValueError('invalid scope')
        if ids != entry['pool_ids']:
            raise ValueError('sensitivity pool membership mismatch')
        for family, mapkey in (('qwen', 'qmap'), ('gemma', 'gmap')):
            scores = {}
            for sid in ids:
                row = original[sid]
                if sid in unavailable[threshold]:
                    scores[sid] = abs(float(row['judge_1_score']) - float(row['judge_2_score']))
                else:
                    value = raw[family][sid]['atomic_mean_raw']
                    if calibration == 'isotonic':
                        value = predict(data[mapkey]['model'], value)
                    scores[sid] = abs(float(row['audited_score']) - value)
            ranked = sorted(ids, key=lambda sid: (-scores[sid], sid))[:math.ceil(len(ids) * entry['fraction'])]
            if entry['selected'][family] != ranked:
                raise ValueError('sensitivity ranking mismatch')
    if len(seen) != 108:
        raise ValueError('missing sensitivity configurations')
    print(json.dumps({'valid': True, 'selection_pairs_verified': len(seen), 'human_labels_read': False}))


if __name__ == '__main__':
    main()
