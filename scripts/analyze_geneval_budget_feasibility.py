"""Fixed-rule audit-budget planning; separates oracle risk from label-free bounds."""
from __future__ import annotations

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

try:
    from . import analyze_geneval_score_correction as correction
except ImportError:
    import analyze_geneval_score_correction as correction

GOALS = (.02, .05)
TOL = 1e-14


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def write(path, value):
    with Path(path).open('x', encoding='utf-8') as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def first_and_stable(pairs, threshold):
    """Earliest eligible budget and earliest with all larger budgets eligible."""
    ordered = sorted(pairs)
    first = next((b for b, value in ordered if value <= threshold + TOL), None)
    suffix_max = -math.inf
    stable = None
    for b, value in reversed(ordered):
        suffix_max = max(suffix_max, value)
        if suffix_max <= threshold + TOL:
            stable = b
    return {'first': first, 'stable': stable}


def uniform_inverse_budget(variance, n, epsilon):
    if variance < 0 or n < 2 or epsilon <= 0:
        raise ValueError('nonnegative fixed-population variance and precision required')
    if variance == 0:
        return 2
    candidate = max(2, min(n, math.ceil(variance / (epsilon * epsilon + variance / n))))
    # Resolve floating-point proximity to integer boundaries by direct inequality.
    while candidate > 2 and variance * (1 / (candidate - 1) - 1 / n) <= epsilon ** 2 + TOL:
        candidate -= 1
    while variance * (1 / candidate - 1 / n) > epsilon ** 2 + TOL:
        candidate += 1
    return candidate


def label_free_bounds(q, target, random_count, reviewed_count, alpha=.05):
    """Uses no H, sample residuals or unknown population variance."""
    n = len(q)
    remaining = [i for i in range(n) if i not in target]
    m, r = len(remaining), random_count
    if reviewed_count == n:
        return {'mse_upper': 0., 'hoeffding_radius': 0., 'ci_halfwidth_upper': 0., 'logical_halfwidth': 0.}
    if not 2 <= r <= m or reviewed_count != len(target) + r:
        raise ValueError('valid positive-probability design required')
    width = 1 + float(np.max(q[remaining]) - np.min(q[remaining]))
    variance_upper = m / (m - 1) * width * width / 4
    factor = (m / n) ** 2 * (1 - r / m) / r
    radius = m / n * width * math.sqrt(math.log(2 / alpha) / (2 * r))
    logical = (n - reviewed_count) / (2 * n)
    return {'mse_upper': factor * variance_upper, 'hoeffding_radius': radius,
            'ci_halfwidth_upper': min(radius, logical), 'logical_halfwidth': logical}


def method_profile(rows, humans, dataset, variant, method):
    n = len(rows)
    q0 = np.array([r['q'][variant] for r in rows])
    q = np.zeros(n) if method == 'uniform_human' else q0
    y = np.array([humans[r['sample_id']] for r in rows], dtype=float)
    ordered = correction.target_order(rows, dataset, variant, method) if method.startswith('hybrid_') else []
    profile = []
    for b in range(2, n + 1):
        k, r = correction.allocation(n, b, method.startswith('hybrid_'))
        target = ordered[:k]
        var = correction.exact_variance(q, y, target, r)
        bound = label_free_bounds(q, target, r, b)
        if var > bound['mse_upper'] + TOL:
            raise ValueError('known-population variance exceeds universal range bound')
        profile.append({'budget': b, 'targeted': k, 'random': r, 'oracle_mse': var, 'oracle_rmse': math.sqrt(var), **bound})
    summaries = []
    for epsilon in GOALS:
        oracle = first_and_stable([(p['budget'], p['oracle_mse']) for p in profile], epsilon ** 2)
        sufficient_rmse = first_and_stable([(p['budget'], p['mse_upper']) for p in profile], epsilon ** 2)
        sufficient_ci = first_and_stable([(p['budget'], p['ci_halfwidth_upper']) for p in profile], epsilon)
        logical_budget = next(b for b in range(2, n + 1) if (n - b) / (2 * n) <= epsilon + TOL)
        if method in ('uniform_human', 'uniform_residual'):
            inverse = uniform_inverse_budget(float((y - q).var(ddof=1)), n, epsilon)
            if inverse != oracle['stable'] or inverse != oracle['first']:
                raise ValueError('uniform inverse and full budget profile disagree')
        summaries.append({'epsilon': epsilon, 'oracle_rmse_budget': oracle, 'range_bound_rmse_sufficient_budget': sufficient_rmse,
                          'interval_halfwidth_sufficient_budget': sufficient_ci, 'logical_interval_sufficient_budget': logical_budget,
                          'oracle_selected_allocation': {key: profile[oracle['stable'] - 2][key] for key in ['targeted', 'random']},
                          'oracle_fraction': oracle['stable'] / n, 'ci_sufficient_fraction': sufficient_ci['stable'] / n})
    return {'method': method, 'n': n, 'profile': profile, 'goals': summaries}


def analyze(features, references):
    correction.validate_features(features)
    scopes = []
    for dataset, populations in features.items():
        methods = ('uniform_human', 'uniform_residual', 'hybrid_reject') if dataset == 'old_geneval' else ('uniform_human', 'uniform_residual', 'hybrid_gap', 'hybrid_disagreement', 'hybrid_yes_low_gm')
        for source, rows in populations.items():
            humans = references[dataset][source]
            if set(humans) != {r['sample_id'] for r in rows} or any(type(h) is not int or h not in (0, 1) for h in humans.values()):
                raise ValueError('frozen complete binary references required')
            truth = sum(humans.values()) / len(rows)
            for variant in sorted(rows[0]['q']):
                auto = sum(r['q'][variant] for r in rows) / len(rows)
                scopes.append({'dataset': dataset, 'source': source, 'variant': variant, 'n': len(rows), 'human_mean': truth, 'auto_score': auto,
                    'no_audit_oracle_rmse': abs(auto - truth), 'no_audit_oracle_meets_goal': {str(eps): abs(auto - truth) <= eps + TOL for eps in GOALS},
                    'methods': [method_profile(rows, humans, dataset, variant, method) for method in methods]})
    totals = []
    for dataset in features:
        variants = sorted(next(iter(features[dataset].values()))[0]['q'])
        for variant in variants:
            members = [s for s in scopes if s['dataset'] == dataset and s['variant'] == variant]
            for method in [m['method'] for m in members[0]['methods']]:
                for epsilon in GOALS:
                    goals = [next(g for g in next(m for m in s['methods'] if m['method'] == method)['goals'] if g['epsilon'] == epsilon) for s in members]
                    totals.append({'dataset': dataset, 'variant': variant, 'method': method, 'epsilon': epsilon,
                        'images': sum(s['n'] for s in members), 'oracle_rmse_total_reviews': sum(g['oracle_rmse_budget']['stable'] for g in goals),
                        'range_rmse_sufficient_total_reviews': sum(g['range_bound_rmse_sufficient_budget']['stable'] for g in goals),
                        'ci_halfwidth_sufficient_total_reviews': sum(g['interval_halfwidth_sufficient_budget']['stable'] for g in goals),
                        'logical_interval_sufficient_total_reviews': sum(g['logical_interval_sufficient_budget'] for g in goals),
                        'each_source_not_pooled_error_target': True, 'not_joint_95_percent_coverage': True})
    return {'scope': 'post_reveal_budget_planning_oracle_and_sufficient_bounds_not_new_validation', 'goals': GOALS,
            'minimum_stochastic_budget': 2, 'alpha': .05, 'new_inference': False, 'new_human_labels': False, 'scopes': scopes, 'totals': totals}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['previous-run', 'protocol', 'output']:
        p.add_argument('--' + key, type=Path, required=True)
    args = p.parse_args()
    if args.output.exists() or not args.output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('fresh project-private Temp output required')
    previous = read(args.previous_run / 'results/analysis.json')
    for field, path in [('features_sha256', args.previous_run / 'features.json'), ('references_sha256', args.previous_run / 'references.json'),
                        ('manifest_sha256', args.previous_run / 'input-manifest.json'), ('analyzer_sha256', Path(correction.__file__))]:
        if previous['identity'][field] != sha(path):
            raise ValueError('previous score-correction inputs or code changed')
    for relative, expected in read(args.previous_run / 'input-manifest.json')['original_source_sha256'].items():
        if sha(relative) != expected:
            raise ValueError('original source evidence changed')
    args.output.mkdir(parents=True)
    freeze = {'protocol_sha256': sha(args.protocol), 'analyzer_sha256': sha(Path(__file__)), 'correction_source_sha256': sha(Path(correction.__file__)),
              'previous_analysis_sha256': sha(args.previous_run / 'results/analysis.json'), 'features_sha256': sha(args.previous_run / 'features.json'),
              'references_sha256': sha(args.previous_run / 'references.json'), 'goals': GOALS}
    write(args.output / 'input-freeze.json', freeze)
    result = analyze(read(args.previous_run / 'features.json'), read(args.previous_run / 'references.json'))
    result['input_freeze_sha256'] = sha(args.output / 'input-freeze.json')
    write(args.output / 'analysis.json', result)
    main_scopes = [s for s in result['scopes'] if s['dataset'] == 'geneval2' and s['variant'] == 'recent_gm']
    print(json.dumps({'scopes': len(result['scopes']), 'profiles': sum(len(s['methods']) for s in result['scopes']),
        'primary': [{'source': s['source'], 'no_audit_oracle_rmse': s['no_audit_oracle_rmse'], 'methods': [{k: v for k, v in m.items() if k != 'profile'} for m in s['methods']]} for s in main_scopes]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
