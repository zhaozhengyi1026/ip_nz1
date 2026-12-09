"""Fixed, post-reveal budget audit on existing same-image GenEval2 scores.

Select reads only frozen features; evaluate separately joins private references.
No model imports or inference. All outputs are private until independently checked.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from functools import lru_cache
import hashlib
import json
import math
from pathlib import Path
import random

JUDGES = ('earlier_qwen25_7b', 'recent_qwen3_8b')
METHODS = ('disagreement', 'low_vqa', 'low_gm', 'raw_gap', 'rank_gap')
FRACTIONS = (.05, .10, .20)
CONTRASTS = (('raw_gap', 'disagreement'), ('raw_gap', 'low_gm'), ('raw_gap', 'low_vqa'), ('raw_gap', 'random'), ('rank_gap', 'disagreement'), ('rank_gap', 'low_gm'))
METRICS = ('recall', 'precision', 'shared_recall')
SEED, RESAMPLES, MIN_VALID = 6910, 2000, 200


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def validate_features(rows, unique=True):
    if not rows:
        raise ValueError('nonempty features required')
    if unique and len({r['sample_id'] for r in rows}) != len(rows):
        raise ValueError('duplicate input image')
    for r in rows:
        if set(r) != {'sample_id', 'prompt_id', 'source', 'scores'}:
            raise ValueError('feature schema excludes human references and flow events')
        if not all(isinstance(r[k], str) and r[k] for k in ['sample_id', 'prompt_id', 'source']):
            raise ValueError('string identities required')
        if r['source'] not in ('sdxl', 'qwen_image') or set(r['scores']) != set(JUDGES):
            raise ValueError('fixed sources and judges required')
        for s in r['scores'].values():
            if set(s) != {'vqa', 'gm', 'hard'} or type(s['hard']) is not int or s['hard'] not in (0, 1):
                raise ValueError('fixed score schema required')
            for k in ['vqa', 'gm']:
                # Preserve existing float32 probability-mass sums. A few frozen
                # values exceed one by <1e-8; clipping would change raw gaps.
                if isinstance(s[k], bool) or not isinstance(s[k], (int, float)) or not math.isfinite(s[k]) or not 0 <= s[k] <= 1 + 1e-7:
                    raise ValueError('finite probability scores within float32 rounding tolerance required')


def midranks(values):
    n = len(values)
    if n == 1:
        return [.5]
    order = sorted(range(n), key=values.__getitem__)
    result = [0.] * n
    left = 0
    while left < n:
        right = left + 1
        while right < n and values[order[right]] == values[order[left]]:
            right += 1
        value = (left + right - 1) / (2 * (n - 1))
        for i in order[left:right]:
            result[i] = value
        left = right
    return result


@lru_cache(maxsize=None)
def tie_key(sid):
    return hashlib.sha256(f'{SEED}|{sid}'.encode()).hexdigest()


def priorities(rows, judge):
    p = [r['scores'][judge]['vqa'] for r in rows]
    g = [r['scores'][judge]['gm'] for r in rows]
    rp, rg = midranks(p), midranks(g)
    return {
        'disagreement': [abs(r['scores'][JUDGES[0]]['vqa'] - r['scores'][JUDGES[1]]['vqa']) for r in rows],
        'low_vqa': [1 - x for x in p],
        'low_gm': [1 - x for x in g],
        'raw_gap': [abs(x - y) for x, y in zip(p, g)],
        'rank_gap': [abs(x - y) for x, y in zip(rp, rg)],
    }


def rankings(rows, judge):
    return {m: sorted(range(len(rows)), key=lambda i: (-s[i], tie_key(rows[i]['sample_id']), i)) for m, s in priorities(rows, judge).items()}


def budget(n, fraction):
    if n < 1 or fraction not in FRACTIONS:
        raise ValueError('fixed budget and positive pool required')
    return math.ceil(n * fraction)


def selected_indices(rows, judge, fraction):
    return {m: order[:budget(len(rows), fraction)] for m, order in rankings(rows, judge).items()}


def quantile(values, q):
    v = sorted(values)
    at = (len(v) - 1) * q
    lo = math.floor(at)
    return v[lo] + (v[math.ceil(at)] - v[lo]) * (at - lo)


def hypergeom(n, k, b):
    denominator = math.comb(n, b)
    distribution = [[x, math.comb(k, x) * math.comb(n - k, b - x) / denominator] for x in range(max(0, b - (n - k)), min(k, b) + 1)]
    def discrete_q(q):
        mass = 0.
        for x, probability in distribution:
            mass += probability
            if mass >= q:
                return x
        return distribution[-1][0]
    return {'expected_captured': b * k / n, 'recall': b / n if k else None, 'precision': k / n,
            'captured_prediction_interval_95': [discrete_q(.025), discrete_q(.975)], 'distribution': distribution}


def errors(rows, humans, judge):
    return [int(r['scores'][judge]['hard'] != humans[r['sample_id']]) for r in rows]


def shared_errors(rows, humans):
    return [int(all(r['scores'][j]['hard'] != humans[r['sample_id']] for j in JUDGES)) for r in rows]


def metric(error, shared, chosen):
    hit = sum(error[i] for i in chosen)
    common_hit = sum(shared[i] for i in chosen)
    return {'captured': hit, 'errors': sum(error), 'budget': len(chosen),
            'recall': hit / sum(error) if sum(error) else None, 'precision': hit / len(chosen),
            'shared_captured': common_hit, 'shared_errors': sum(shared), 'shared_recall': common_hit / sum(shared) if sum(shared) else None}


def evaluate_pool(rows, humans, distribution=False):
    out = {}
    shared = shared_errors(rows, humans)
    for judge in JUDGES:
        err = errors(rows, humans, judge)
        order = rankings(rows, judge)
        for fraction in FRACTIONS:
            b = budget(len(rows), fraction)
            methods = {m: metric(err, shared, ids[:b]) for m, ids in order.items()}
            random_result = {'expected_captured': b * sum(err) / len(rows), 'recall': b / len(rows) if sum(err) else None,
                             'precision': sum(err) / len(rows), 'shared_recall': b / len(rows) if sum(shared) else None,
                             'expected_shared_captured': b * sum(shared) / len(rows)}
            if distribution:
                random_result['error_distribution'] = hypergeom(len(rows), sum(err), b)
                random_result['shared_distribution'] = hypergeom(len(rows), sum(shared), b)
            methods['random'] = random_result
            comparisons = {a + '_minus_' + z: {k: methods[a][k] - methods[z][k] if methods[a][k] is not None and methods[z][k] is not None else None for k in METRICS} for a, z in CONTRASTS}
            out[judge + '/' + str(fraction)] = {'images': len(rows), 'errors': sum(err), 'budget': b, 'methods': methods, 'contrasts': comparisons}
    return out


def flatten(points):
    result = {}
    for key, cell in points.items():
        for name, method in cell['methods'].items():
            for m in METRICS:
                result[key + '/method/' + name + '/' + m] = method[m]
        for name, values in cell['contrasts'].items():
            for m, value in values.items():
                result[key + '/contrast/' + name + '/' + m] = value
    return result


def bootstrap(rows, humans, resamples=RESAMPLES, seed=SEED, min_valid=MIN_VALID):
    groups = defaultdict(list)
    for r in rows:
        groups[r['prompt_id']].append(r)
    keys = sorted(groups)
    rng = random.Random(seed)
    values = {k: [] for k in flatten(evaluate_pool(rows, humans))}
    n_sizes, b_sizes = [], []
    for _ in range(resamples):
        sample = [r for key in rng.choices(keys, k=len(keys)) for r in groups[key]]
        n_sizes.append(len(sample))
        b_sizes.append(budget(len(sample), .10))
        for k, value in flatten(evaluate_pool(sample, humans)).items():
            if value is not None:
                values[k].append(value)
    return {'resampling_unit': 'prompt_cluster_all_sources_judges_and_methods_reselected', 'prompt_clusters': len(keys),
            'attempted': resamples, 'seed': seed, 'min_valid': min_valid,
            'sample_images_range': [min(n_sizes), max(n_sizes)], 'main_budget_range': [min(b_sizes), max(b_sizes)],
            'valid': {k: len(v) for k, v in values.items()},
            'intervals': {k: [quantile(v, .025), quantile(v, .975)] if len(v) >= min_valid else None for k, v in values.items()}}


def get_pools(features, manifest):
    validate_features(features)
    by_id = {r['sample_id']: r for r in features}
    if set(manifest['pools']) != {'primary128', 'without_bulk113'}:
        raise ValueError('two frozen pools required')
    result = {}
    for name, ids in manifest['pools'].items():
        if len(ids) != len(set(ids)) or any(s not in by_id for s in ids):
            raise ValueError('invalid pool membership')
        result[name] = [by_id[s] for s in ids]
    if len(result['primary128']) != 128 or len(result['without_bulk113']) != 113 or set(manifest['pools']['primary128']) != set(by_id):
        raise ValueError('fixed 128/113 membership required')
    groups = defaultdict(list)
    for r in features:
        groups[r['prompt_id']].append(r['source'])
    if len(groups) != 64 or any(sorted(s) != ['qwen_image', 'sdxl'] for s in groups.values()):
        raise ValueError('64 complete paired prompts required')
    return result


def make_selections(features, manifest):
    pools = get_pools(features, manifest)
    return {pool: {j: {str(f): {m: [rows[i]['sample_id'] for i in ids] for m, ids in selected_indices(rows, j, f).items()} for f in FRACTIONS} for j in JUDGES} for pool, rows in pools.items()}


def source_allocations(rows, humans, judge, fraction):
    err, shared = errors(rows, humans, judge), shared_errors(rows, humans)
    return {m: {source: {'selected': sum(rows[i]['source'] == source for i in ids),
                        'captured': sum(err[i] for i in ids if rows[i]['source'] == source),
                        'errors': sum(e for e, r in zip(err, rows) if r['source'] == source),
                        'shared_captured': sum(shared[i] for i in ids if rows[i]['source'] == source)}
                for source in ('sdxl', 'qwen_image')} for m, ids in selected_indices(rows, judge, fraction).items()}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=('select', 'evaluate'))
    for k in ['features', 'manifest', 'protocol', 'output']:
        p.add_argument('--' + k, required=True, type=Path)
    p.add_argument('--references', type=Path)
    a = p.parse_args()
    a.output.mkdir(exist_ok=True, parents=True)
    if not a.output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('private project Temp output required')
    features, manifest = read(a.features), read(a.manifest)
    for name, expected in manifest['original_input_sha256'].items():
        if sha(name) != expected:
            raise ValueError('original frozen input changed: ' + name)
    identity = {'features_sha256': sha(a.features), 'manifest_sha256': sha(a.manifest), 'protocol_sha256': sha(a.protocol), 'analyzer_sha256': sha(__file__),
                'methods': METHODS, 'judges': JUDGES, 'fractions': FRACTIONS, 'seed': SEED, 'resamples': RESAMPLES}
    # JSON normalization makes the select/evaluate identity comparison exact.
    identity = json.loads(json.dumps(identity))
    selections = make_selections(features, manifest)
    if a.phase == 'select':
        if a.references is not None:
            raise ValueError('selection phase does not accept human reference path')
        write(a.output / 'selection-freeze.json', {'identity': identity, 'feature_file_has_human_references': False, 'post_reveal_study': True, 'selections': selections})
        print(json.dumps({'phase': 'select', 'pools': {k: len(v) for k, v in manifest['pools'].items()}, 'selection_sha256': sha(a.output / 'selection-freeze.json')}))
        return
    if a.references is None:
        raise ValueError('references required after selection freeze')
    frozen = read(a.output / 'selection-freeze.json')
    if frozen['identity'] != identity or frozen['selections'] != selections:
        raise ValueError('selection/code/input/protocol changed after freeze')
    references = read(a.references)
    if len(references) != 128 or len({r['sample_id'] for r in references}) != 128:
        raise ValueError('complete unique reference file required')
    humans = {r['sample_id']: r['human'] for r in references}
    if set(humans) != {r['sample_id'] for r in features} or any(type(v) is not int or v not in (0, 1) for v in humans.values()):
        raise ValueError('fixed complete binary human references required')
    remaining = {r['sample_id'] for r in references if not r['bulk_event']}
    if remaining != set(manifest['pools']['without_bulk113']):
        raise ValueError('flow sensitivity pool does not match original event metadata')
    result = {'scope': 'post_reveal_exploratory_same_geneval2_pool_error_audit_not_temporal_drift', 'identity': identity,
              'references_sha256': sha(a.references), 'selection_sha256': sha(a.output / 'selection-freeze.json'), 'new_inference': False, 'pools': {}}
    for name, rows in get_pools(features, manifest).items():
        result['pools'][name] = {'images': len(rows), 'human_positive': sum(humans[r['sample_id']] for r in rows), 'shared_errors': sum(shared_errors(rows, humans)),
                               'points': evaluate_pool(rows, humans, distribution=True), 'bootstrap': bootstrap(rows, humans),
                               'main_budget_source_allocations': {j: source_allocations(rows, humans, j, .10) for j in JUDGES}}
    write(a.output / 'analysis.json', result)
    print(json.dumps({'phase': 'evaluate', 'analysis_sha256': sha(a.output / 'analysis.json'), 'main': {name: data['points'][JUDGES[0] + '/0.1'] for name, data in result['pools'].items()}}, ensure_ascii=False))


if __name__ == '__main__':
    main()
