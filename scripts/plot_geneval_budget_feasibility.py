"""Budget planning visualization with oracle and sufficient guarantees separated."""
import argparse
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['analysis', 'verification', 'output']:
        p.add_argument('--' + key, type=Path, required=True)
    args = p.parse_args()
    read = lambda p: json.loads(p.read_text(encoding='utf-8'))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    a, proof = read(args.analysis), read(args.verification)
    assert proof['passed'] and proof['analysis_sha256'] == sha(args.analysis)
    args.output.mkdir(parents=True, exist_ok=False)
    selected = {s['source']: s for s in a['scopes'] if s['dataset'] == 'geneval2' and s['variant'] == 'recent_gm'}
    methods = ['uniform_human', 'uniform_residual', 'hybrid_gap']
    names = ['Uniform human mean', 'Uniform residual', 'Fixed hybrid gap']
    colors = ['#8B9CA6', '#167E7D', '#C86C3B']
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none'})
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.5))
    for ax, source, title in [(axes[0, 0], 'sdxl', 'A  SDXL: fixed-pool oracle RMSE'), (axes[0, 1], 'qwen_image', 'B  Qwen-Image: fixed-pool oracle RMSE')]:
        scope = selected[source]
        for method, name, color in zip(methods, names, colors):
            profile = next(m for m in scope['methods'] if m['method'] == method)['profile']
            ax.plot([p['budget'] for p in profile], [100 * p['oracle_rmse'] for p in profile], label=name, color=color, linewidth=2)
        ax.axhline(2, color='#5E6062', linestyle='--', linewidth=1)
        ax.axhline(5, color='#5E6062', linestyle=':', linewidth=1)
        ax.text(63, 2.2, '2 pp', ha='right', fontsize=9)
        ax.text(63, 5.2, '5 pp', ha='right', fontsize=9)
        ax.set(xlabel='Reviews per generator (64 images)', ylabel='Oracle RMSE (percentage points)', xlim=(2, 64), ylim=(0, None), title=title)
        ax.grid(axis='y', alpha=.16)
    axes[0, 1].legend(frameon=False, fontsize=9, loc='upper right')
    groups = [('sdxl', .05), ('qwen_image', .05), ('sdxl', .02), ('qwen_image', .02)]
    x = np.arange(4)
    for index, (method, name, color) in enumerate(zip(methods, names, colors)):
        values = []
        for source, eps in groups:
            goal = next(g for g in next(m for m in selected[source]['methods'] if m['method'] == method)['goals'] if g['epsilon'] == eps)
            values.append(goal['oracle_rmse_budget']['stable'])
        positions = x + (index - 1) * .25
        axes[1, 0].bar(positions, values, .25, color=color, label=name)
        for pos, value in zip(positions, values):
            axes[1, 0].text(pos, value + .9, str(value), ha='center', fontsize=9)
    cases = [('oracle_rmse_budget', 'Oracle RMSE', colors[1]), ('range_bound_rmse_sufficient_budget', 'Range-bound RMSE', '#8295A4'), ('interval_halfwidth_sufficient_budget', 'CI width: sufficient', '#8D72A4')]
    for index, (key, name, color) in enumerate(cases):
        values = []
        for source, eps in groups:
            goal = next(g for g in next(m for m in selected[source]['methods'] if m['method'] == 'uniform_residual')['goals'] if g['epsilon'] == eps)
            values.append(goal[key]['stable'])
        positions = x + (index - 1) * .25
        axes[1, 1].bar(positions, values, .25, color=color, label=name)
        for pos, value in zip(positions, values):
            axes[1, 1].text(pos, value + .9, str(value), ha='center', fontsize=9)
    for ax, title in [(axes[1, 0], 'C  Oracle planning from complete labels'), (axes[1, 1], 'D  Planning and label-free sufficient bounds')]:
        ax.set(xticks=x, xticklabels=['SDXL\n5 pp', 'Qwen\n5 pp', 'SDXL\n2 pp', 'Qwen\n2 pp'], ylim=(0, 72), ylabel='Reviews needed per 64-image source', title=title)
        ax.legend(frameon=False, fontsize=8, loc='upper center', bbox_to_anchor=(.5, -.15), ncol=3)
    fig.suptitle('How much human review is needed? Precision and guarantee are different targets', fontsize=15, y=.97)
    fig.subplots_adjust(left=.075, right=.98, top=.89, bottom=.19, hspace=.36, wspace=.24)
    fig.text(.075, .075, 'Oracle budgets use existing complete labels; they are not prospective sample-size guarantees. Main model: Qwen3 GM, N = 64 per source.', fontsize=10)
    fig.text(.075, .035, 'Bounds are sufficient under the specified construction, not minimum necessary budgets. CI half-width is not the unbiased point-estimate error.', fontsize=9)
    for ext in ['png', 'svg']:
        fig.savefig(args.output / ('geneval-budget-feasibility.' + ext), dpi=180, facecolor='white')
    plt.close(fig)
    public = {k: a[k] for k in ['scope', 'goals', 'minimum_stochastic_budget', 'alpha', 'new_inference', 'new_human_labels', 'totals']}
    public['scopes'] = [{**{k: v for k, v in s.items() if k != 'methods'}, 'methods': [{k: v for k, v in m.items() if k != 'profile'} for m in s['methods']]} for s in a['scopes']]
    public['primary_budget_curves'] = list(selected.values())
    public.update({'analysis_sha256': sha(args.analysis), 'plotter_sha256': sha(Path(__file__)), 'individual_labels_and_sampling_orders_excluded': True,
                   'sufficient_bounds_are_not_information_theoretic_lower_bounds': True})
    with (args.output / 'aggregate.json').open('x', encoding='utf-8') as f:
        json.dump(public, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'figure': str(args.output / 'geneval-budget-feasibility.png'), 'aggregate_bytes': (args.output / 'aggregate.json').stat().st_size}))


if __name__ == '__main__':
    main()
