"""Fixed-population, design-based score correction using cached benchmark data."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy.stats import t

FRACTIONS = (.05, .10, .20)
REPLAYS, SEED, ALPHA, EPS = 10000, 6910, .05, 1e-12
RANDOM_METHODS = ('uniform_human', 'uniform_residual')


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def seed_for(dataset, source, fraction):
    return int.from_bytes(hashlib.sha256(f'{SEED}|{dataset}|{source}|{fraction}'.encode()).digest()[:8], 'big')


def budget(n, fraction):
    return math.ceil(n * fraction)


def allocation(n, b, hybrid):
    if not 2 <= b <= n:
        raise ValueError('budget must permit at least two random reviews')
    k = min(b // 2, b - 2) if hybrid else 0
    return k, b - k


def tie(sid):
    return hashlib.sha256(f'{SEED}|{sid}'.encode()).hexdigest()


def target_order(rows, dataset, variant, rule):
    keys = [tie(r['sample_id']) for r in rows]
    if dataset == 'old_geneval':
        if rule != 'hybrid_reject':
            raise ValueError('only fixed old-evaluator rejection rule is allowed')
        priority = [1 - r['machine']['official']['hard'] for r in rows]
        return sorted(range(len(rows)), key=lambda i: (-priority[i], keys[i]))
    judge = variant.split('_')[0]
    if rule == 'hybrid_yes_low_gm':
        return sorted(range(len(rows)), key=lambda i: (-rows[i]['machine'][judge]['hard'], rows[i]['machine'][judge]['gm'], keys[i]))
    if rule == 'hybrid_gap':
        priority = [abs(r['machine'][judge]['vqa'] - r['machine'][judge]['gm']) for r in rows]
    elif rule == 'hybrid_disagreement':
        priority = [abs(r['machine']['earlier']['vqa'] - r['machine']['recent']['vqa']) for r in rows]
    else:
        raise ValueError('undeclared targeting rule')
    return sorted(range(len(rows)), key=lambda i: (-priority[i], keys[i]))


def validate_features(features):
    if set(features) != {'old_geneval', 'geneval2'}:
        raise ValueError('fixed datasets required')
    for dataset, populations in features.items():
        expected_sources = {'sdv2_historical', 'if_xl_historical', 'sdxl', 'qwen_image'} if dataset == 'old_geneval' else {'sdxl', 'qwen_image'}
        if set(populations) != expected_sources:
            raise ValueError('fixed source populations required')
        n = 24 if dataset == 'old_geneval' else 64
        for rows in populations.values():
            if len(rows) != n or len({r['sample_id'] for r in rows}) != n or len({r['prompt_id'] for r in rows}) != n:
                raise ValueError('fixed unique prompt/image populations required')
            for r in rows:
                if set(r) != {'sample_id', 'prompt_id', 'q', 'machine'}:
                    raise ValueError('features must exclude human labels')
                q_keys = {'official'} if dataset == 'old_geneval' else {'earlier_vqa', 'earlier_gm', 'recent_vqa', 'recent_gm'}
                if set(r['q']) != q_keys or any(not isinstance(v, (int, float)) or not math.isfinite(v) or not 0 <= v <= 1 + 1e-7 for v in r['q'].values()):
                    raise ValueError('fixed auxiliary score variants required')


def make_designs(features, replays=REPLAYS):
    validate_features(features)
    designs, draws = [], {}
    for dataset, populations in features.items():
        rules = ('hybrid_reject',) if dataset == 'old_geneval' else ('hybrid_gap', 'hybrid_disagreement', 'hybrid_yes_low_gm')
        for source, rows in populations.items():
            n = len(rows)
            for f in FRACTIONS:
                b = budget(n, f)
                rng = np.random.Generator(np.random.PCG64(seed_for(dataset, source, f)))
                priorities = rng.random((replays, n))
                draw_cache = {}
                for variant in sorted(rows[0]['q']):
                    primary_rule = 'hybrid_reject' if dataset == 'old_geneval' else 'hybrid_gap'
                    for method in ('uncorrected', *RANDOM_METHODS, *rules, 'targeted_replace_only'):
                        target = []
                        random_count = 0
                        draw_key = None
                        if method == 'targeted_replace_only':
                            target = target_order(rows, dataset, variant, primary_rule)[:b]
                        elif method not in ('uncorrected',):
                            k, random_count = allocation(n, b, method.startswith('hybrid_'))
                            if k:
                                target = target_order(rows, dataset, variant, method)[:k]
                            remaining = [i for i in range(n) if i not in target]
                            cache_key = (tuple(sorted(target)), random_count)
                            if cache_key not in draw_cache:
                                chosen = np.array(remaining, dtype=np.int64)[np.argsort(priorities[:, remaining], axis=1, kind='stable')[:, :random_count]]
                                draw_key = 'draw_' + str(len(draws))
                                draws[draw_key] = chosen.astype(np.uint8)
                                draw_cache[cache_key] = draw_key
                            draw_key = draw_cache[cache_key]
                        designs.append({'id': 'design_' + str(len(designs)), 'dataset': dataset, 'source': source, 'variant': variant, 'fraction': f,
                                        'n': n, 'nominal_budget': b, 'method': method, 'target': target,
                                        'random_count': random_count, 'draw_key': draw_key,
                                        'labels_used': len(target) + random_count, 'seed': seed_for(dataset, source, f)})
    return designs, draws


def residual_estimates(q, y, target, sample):
    n = len(y)
    target = np.asarray(target, dtype=int)
    m = n - len(target)
    r = sample.shape[1]
    e = y - q
    if r == m:
        return np.full(sample.shape[0], (y[target].sum() + y[sample[0]].sum()) / n)
    return q.mean() + (e[target].sum() + m * e[sample].mean(axis=1)) / n


def exact_variance(q, y, target, r):
    n = len(y)
    remaining = [i for i in range(n) if i not in target]
    m = len(remaining)
    if r == m:
        return 0.
    residual = (y - q)[remaining]
    return float((m / n) ** 2 * (1 - r / m) * residual.var(ddof=1) / r)


def interval_stats(estimates, radius, logical_low, logical_high, truth):
    lo = np.maximum(estimates - radius, logical_low)
    hi = np.minimum(estimates + radius, logical_high)
    empty = lo > hi + EPS
    covered = (~empty) & (lo <= truth + EPS) & (hi >= truth - EPS)
    return {'coverage': float(covered.mean()), 'mean_width': float(np.maximum(0, hi - lo).mean()), 'empty_fraction': float(empty.mean())}


def score_design(design, rows, humans, draws):
    q_original = np.array([r['q'][design['variant']] for r in rows], dtype=float)
    y = np.array([humans[r['sample_id']] for r in rows], dtype=float)
    n, method, target = len(y), design['method'], design['target']
    truth, auto = float(y.mean()), float(q_original.mean())
    random_count = design['random_count']
    if not random_count:
        estimate = auto
        if method == 'targeted_replace_only':
            estimate += float((y - q_original)[target].sum() / n)
        error = estimate - truth
        result = {'truth': truth, 'auto_score': auto, 'exact_design_bias': error, 'exact_design_variance': 0., 'exact_mse': error ** 2, 'exact_rmse': abs(error),
                  'mc_mean': estimate, 'mc_bias': error, 'mc_mae': abs(error), 'mc_mse': error ** 2, 'mc_rmse': abs(error),
                  'point_outside_01_fraction': float(estimate < -EPS or estimate > 1 + EPS), 'approx_t': None, 'conservative_hoeffding': None, 'zero_sample_variance_fraction': None}
        return result, np.full(REPLAYS, estimate)
    q = np.zeros(n) if method == 'uniform_human' else q_original
    sample = draws[design['draw_key']].astype(int)
    estimates = residual_estimates(q, y, target, sample)
    variance = exact_variance(q, y, target, random_count)
    error = estimates - truth
    m = n - len(target)
    r = random_count
    e_sample = (y - q)[sample]
    variance_sample = e_sample.var(axis=1, ddof=1)
    if r == m:
        t_radius = np.zeros(len(estimates))
        h_radius = 0.
    else:
        t_radius = t.ppf(1 - ALPHA / 2, r - 1) * m / n * np.sqrt((1 - r / m) * variance_sample / r)
        remaining = [i for i in range(n) if i not in target]
        bound_width = 1 + float(q[remaining].max() - q[remaining].min())
        h_radius = m / n * bound_width * math.sqrt(math.log(2 / ALPHA) / (2 * r))
    reviewed_y = (y[target].sum() + y[sample].sum(axis=1)) / n
    logical_high = reviewed_y + (n - design['labels_used']) / n
    result = {'truth': truth, 'auto_score': auto, 'exact_design_bias': 0., 'exact_design_variance': variance, 'exact_mse': variance, 'exact_rmse': math.sqrt(variance),
              'mc_mean': float(estimates.mean()), 'mc_bias': float(error.mean()), 'mc_mae': float(np.abs(error).mean()), 'mc_mse': float((error ** 2).mean()), 'mc_rmse': float(np.sqrt((error ** 2).mean())),
              'mc_mean_standard_error': math.sqrt(variance / len(estimates)), 'mc_mse_standard_error': float((error ** 2).std(ddof=1) / math.sqrt(len(estimates))),
              'point_outside_01_fraction': float(((estimates < -EPS) | (estimates > 1 + EPS)).mean()),
              'zero_sample_variance_fraction': float((variance_sample == 0).mean()),
              'approx_t': interval_stats(estimates, t_radius, reviewed_y, logical_high, truth),
              'conservative_hoeffding': interval_stats(estimates, h_radius, reviewed_y, logical_high, truth)}
    return result, estimates


def ranking_summary(designs, results, arrays):
    groups = {}
    for d in designs:
        key = (d['dataset'], d['variant'], d['fraction'], d['method'])
        groups.setdefault(key, []).append(d)
    out = []
    for (dataset, variant, fraction, method), members in groups.items():
        members.sort(key=lambda d: d['source'])
        truth = np.array([results[d['id']]['truth'] for d in members])
        estimates = np.stack([arrays[d['id']] for d in members], axis=1)
        diffs = []
        for i in range(len(members)):
            for j in range(i):
                if abs(truth[i] - truth[j]) > EPS:
                    sign = 1 if truth[i] > truth[j] else -1
                    diffs.append(sign * (estimates[:, i] - estimates[:, j]))
        delta = np.stack(diffs, axis=1)
        out.append({'dataset': dataset, 'variant': variant, 'fraction': fraction, 'method': method, 'true_unequal_pairs': len(diffs),
                    'mean_pair_reversal_fraction': float((delta < -EPS).mean()), 'mean_pair_tie_fraction': float((np.abs(delta) <= EPS).mean()),
                    'all_pairs_strictly_correct_fraction': float((delta > EPS).all(axis=1).mean())})
    return out


def evaluate(designs, features, references, draws):
    results, estimates = {}, {}
    for d in designs:
        rows = features[d['dataset']][d['source']]
        people = references[d['dataset']][d['source']]
        if set(people) != {r['sample_id'] for r in rows} or any(type(y) is not int or y not in (0, 1) for y in people.values()):
            raise ValueError('fixed complete binary references required')
        results[d['id']], estimates[d['id']] = score_design(d, rows, people, draws)
    comparisons = []
    for dataset in features:
        variants = sorted(next(iter(features[dataset].values()))[0]['q'])
        for variant in variants:
            for fraction in FRACTIONS:
                members = [d for d in designs if d['dataset'] == dataset and d['variant'] == variant and d['fraction'] == fraction]
                methods = sorted({d['method'] for d in members})
                values = {method: float(np.mean([results[d['id']]['exact_mse'] for d in members if d['method'] == method])) for method in methods}
                comparisons.append({'dataset': dataset, 'variant': variant, 'fraction': fraction, 'equal_source_macro_mse': values,
                                    'hybrid_minus_uniform_residual_mse': {m: values[m] - values['uniform_residual'] for m in methods if m.startswith('hybrid_')}})
    return {'scope': 'post_reveal_fixed_population_human_mean_correction_not_future_drift_solution', 'replays': REPLAYS,
            'designs': [{**d, 'target': None, 'draw_key': None, **results[d['id']]} for d in designs],
            'macro_comparisons': comparisons, 'ranking': ranking_summary(designs, results, estimates)}, estimates


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('phase', choices=['design', 'evaluate'])
    for key in ['features', 'manifest', 'protocol', 'output']:
        p.add_argument('--' + key, type=Path, required=True)
    p.add_argument('--references', type=Path)
    args = p.parse_args()
    if not args.output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('private project Temp output required')
    args.output.mkdir(parents=True, exist_ok=True)
    features = read(args.features)
    validate_features(features)
    manifest = read(args.manifest)
    for relative, expected in manifest['original_source_sha256'].items():
        if sha(relative) != expected:
            raise ValueError('original cached inputs changed')
    identity = {'features_sha256': sha(args.features), 'manifest_sha256': sha(args.manifest), 'protocol_sha256': sha(args.protocol), 'analyzer_sha256': sha(__file__),
                'numpy': np.__version__, 'replays': REPLAYS, 'seed': SEED, 'alpha': ALPHA}
    if args.phase == 'design':
        if args.references:
            raise ValueError('design stage does not accept reference labels')
        designs, draws = make_designs(features)
        path = args.output / 'private-draws.npz'
        with path.open('xb') as handle:
            np.savez_compressed(handle, **draws)
        write(args.output / 'design-freeze.json', {'identity': identity, 'designs': designs, 'draws_sha256': sha(path), 'feature_file_contains_references': False})
        print(json.dumps({'phase': 'design', 'designs': len(designs), 'distinct_random_draw_arrays': len(draws), 'draws_bytes': path.stat().st_size}))
        return
    if args.references is None:
        raise ValueError('references required only in evaluate stage')
    frozen = read(args.output / 'design-freeze.json')
    if frozen['identity'] != identity or frozen['draws_sha256'] != sha(args.output / 'private-draws.npz'):
        raise ValueError('design/code/protocol/input identity changed')
    arrays = np.load(args.output / 'private-draws.npz', allow_pickle=False)
    result, estimates = evaluate(frozen['designs'], features, read(args.references), arrays)
    result['identity'] = {**identity, 'references_sha256': sha(args.references), 'design_freeze_sha256': sha(args.output / 'design-freeze.json')}
    with (args.output / 'private-estimates.npz').open('xb') as handle:
        np.savez_compressed(handle, **estimates)
    write(args.output / 'analysis.json', result)
    primary = next(r for r in result['macro_comparisons'] if (r['dataset'], r['variant'], r['fraction']) == ('geneval2', 'recent_gm', .1))
    print(json.dumps({'phase': 'evaluate', 'primary': primary, 'analysis_sha256': sha(args.output / 'analysis.json')}))


if __name__ == '__main__':
    main()
