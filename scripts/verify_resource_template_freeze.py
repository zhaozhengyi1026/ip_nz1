"""Reconstruct resource/template scores independently of the signal builder."""
import hashlib
import json
import math
from build_resource_template_freeze import BASE, ROOT, input_paths
from build_exploratory_selection_freeze import read
from select_for_audit import select


def main():
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    freeze = json.loads((BASE / 'resource-selection-freeze.json').read_text(encoding='utf-8'))
    paths = input_paths()
    if freeze['input_sha256'] != {k: digest(p) for k, p in paths.items()}:
        raise ValueError('input hash mismatch')
    if freeze['feature_sha256'] != digest(BASE / 'resource-features.csv'):
        raise ValueError('feature hash mismatch')
    inputs = {k: read(p) for k, p in paths.items()}
    features = read(BASE / 'resource-features.csv')
    ids = set(inputs['manifest'])
    if len(ids) != 2600 or set(features) != ids or any(set(v) != ids for v in inputs.values()):
        raise ValueError('ID mismatch')
    expected = {}
    for sid in ids:
        original, actual = inputs['original'][sid], features[sid]
        values = [float(original[k]) for k in ('judge_1_score', 'judge_2_score')]
        values += [float(inputs[k][sid]['calibrated_score']) for k in
                   ('qwen_alternative', 'gemma_alternative', 'qwen_verification', 'gemma_verification')]
        target, disagreement = sum(values[:2]) / 2, abs(values[0] - values[1])
        derived = dict(audited_score=target, original_disagreement=disagreement,
                       four_score_range_unrestricted=max(values[:4])-min(values[:4]),
                       six_score_range_unrestricted=max(values)-min(values))
        qa, va = [inputs[k][sid]['available'] == 'True' for k in ('original_wrapper', 'verification_wrapper')]
        for calls, size in ((2, 4), (4, 6)):
            eligible = qa and int(original['atomic_question_count']) >= calls
            derived[f'holistic_{calls}_call_control'] = max(values[:size])-min(values[:size]) if eligible else disagreement
            derived[f'atomic_{calls}_call_control'] = abs(target-float(original['atomic_score'])) if eligible else disagreement
        for name, key in (('original', 'original_wrapper'), ('verification', 'verification_wrapper')):
            derived[name+'_wrapper_discrepancy'] = abs(target-float(inputs[key][sid]['calibrated_score'])) if qa and va else disagreement
        for key, value in derived.items():
            observed = float(actual[key])
            if not math.isfinite(observed) or abs(observed-value) > 1e-12:
                raise ValueError(f'derived mismatch: {sid}/{key}')
        for key in ('prompt_group', 'experiment_pool'):
            if actual[key] != inputs['manifest'][sid][key]:
                raise ValueError('manifest mapping mismatch')
        if actual['original_wrapper_available'] != str(qa) or actual['verification_wrapper_available'] != str(va):
            raise ValueError('availability mismatch')
        expected[sid] = derived
    seen = set()
    for selection in freeze['selections']:
        pool, fraction, method = selection['pool'], selection['fraction'], selection['method']
        key = pool, fraction, method
        if key in seen:
            raise ValueError('duplicate selection group')
        seen.add(key)
        subset = [sid for sid in inputs['manifest'] if pool == 'all' or features[sid]['experiment_pool'] == pool]
        budget = math.ceil(len(subset)*fraction)
        if method == 'original_full_discrepancy':
            ranked = [r['sample_id'] for r in select([inputs['original'][sid] for sid in subset],
                                                    'discrepancy', budget, seed=6910, alpha=.25)]
        else:
            ranked = sorted(subset, key=lambda sid: (-expected[sid][method], sid))[:budget]
        if selection['budget'] != budget or selection['selected_ids'] != ranked:
            raise ValueError('selection mismatch')
    methods = set(next(iter(expected.values()))) - {'audited_score'} | {'original_full_discrepancy'}
    required = {(p, f, m) for p in ('all', 'test_seen_generators', 'test_heldout_generator')
                for f in (.05, .10, .20) for m in methods}
    if seen != required:
        raise ValueError('selection coverage mismatch')
    print(json.dumps(dict(valid=True, rows=len(ids), selection_groups=len(seen), human_labels_read=False)))


if __name__ == '__main__':
    main()
