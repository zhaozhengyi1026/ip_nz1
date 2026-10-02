"""Independently validate wrapper sensitivity membership and selections."""
import hashlib
import json
import math
from build_resource_template_freeze import BASE, OLD, ROOT
from build_exploratory_selection_freeze import read
from atomic_availability import paired_unavailable_ids
from calibrate_automatic_features import predict


def main():
    paths = dict(original=ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
                 manifest=ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
                 old=ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json',
                 new=BASE / 'test/qwen-verification-atomic.json',
                 old_map=OLD / 'qwen-atomic-calibration.json',
                 new_map=BASE / 'qwen-verification-atomic-calibration.json')
    freeze = json.loads((BASE / 'wrapper-sensitivity-freeze.json').read_text(encoding='utf-8'))
    if freeze['source_sha256'] != {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()}:
        raise ValueError('input hash mismatch')
    original, manifest = read(paths['original']), read(paths['manifest'])
    data = {k: json.loads(p.read_text(encoding='utf-8')) for k, p in paths.items()
            if k not in ('original', 'manifest')}
    raw = {k: {r['sample_id']: r for r in data[k]['results']} for k in ('old', 'new')}
    missing = {t: paired_unavailable_ids(data['old']['results'], data['new']['results'], t) for t in (.1, .5, .9)}
    seen = set()
    for entry in freeze['selections']:
        t, calibration, pool, scope, fraction = [entry[k] for k in ('threshold', 'calibration', 'pool', 'scope', 'fraction')]
        key = t, calibration, pool, scope, fraction
        if key in seen:
            raise ValueError('duplicate group')
        seen.add(key)
        ids = [sid for sid in original if pool == 'all' or manifest[sid]['experiment_pool'] == pool]
        if entry['union_unavailable_count'] != len(set(ids) & missing[t]):
            raise ValueError('missingness mismatch')
        if scope == 'common_available_only':
            ids = [sid for sid in ids if sid not in missing[t]]
        elif scope != 'with_shared_fallback':
            raise ValueError('unknown scope')
        if ids != entry['pool_ids'] or set(entry['selected']) != {'original', 'verification'}:
            raise ValueError('membership mismatch')
        for wrapper, channel in (('original', 'old'), ('verification', 'new')):
            scores = {}
            for sid in ids:
                row = original[sid]
                if sid in missing[t]:
                    scores[sid] = abs(float(row['judge_1_score'])-float(row['judge_2_score']))
                else:
                    value = raw[channel][sid]['atomic_mean_raw']
                    if calibration == 'isotonic':
                        value = predict(data[channel+'_map']['model'], value)
                    scores[sid] = abs(float(row['audited_score'])-value)
            ranked = sorted(ids, key=lambda sid: (-scores[sid], sid))[:math.ceil(len(ids)*fraction)]
            if entry['selected'][wrapper] != ranked:
                raise ValueError('selection mismatch')
    required = {(t, c, p, s, f) for t in (.1, .5, .9) for c in ('identity', 'isotonic')
                for p in ('all', 'test_seen_generators', 'test_heldout_generator')
                for s in ('with_shared_fallback', 'common_available_only') for f in (.05, .1, .2)}
    if seen != required:
        raise ValueError('configuration coverage mismatch')
    print(json.dumps(dict(valid=True, selection_pairs_verified=len(seen), human_labels_read=False)))


if __name__ == '__main__':
    main()
