"""Scientific aggregate figure for finite-population score-correction replay."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['analysis', 'verification', 'decomposition', 'output']:
        p.add_argument('--' + key, type=Path, required=True)
    args = p.parse_args()
    read = lambda p: json.loads(p.read_text(encoding='utf-8'))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    a, proof = read(args.analysis), read(args.verification)
    assert proof['passed'] and proof['analysis_sha256'] == sha(args.analysis)
    args.output.mkdir(parents=True, exist_ok=False)
    methods = ['uncorrected', 'uniform_human', 'uniform_residual', 'hybrid_gap', 'targeted_replace_only']
    labels = ['Uncorrected score', 'Uniform human mean', 'Uniform residual correction', 'Targeted + random residual', 'Targeted replacement (biased)']
    colors = ['#38464E', '#91A5B0', '#1C7A78', '#C66A3B', '#8875A8']
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none'})
    fig, axes = plt.subplots(2, 2, figsize=(15.5, 10.4))
    for axis, dataset, variant, budgets, title in [(axes[0, 0], 'geneval2', 'recent_gm', [4, 7, 13], 'A  GenEval2 / Qwen3 GM'), (axes[0, 1], 'old_geneval', 'official', [2, 3, 5], 'B  Original GenEval / fixed evaluator')]:
        cells = sorted([c for c in a['macro_comparisons'] if c['dataset'] == dataset and c['variant'] == variant], key=lambda d: d['fraction'])
        for method, name, color in zip(methods, labels, colors):
            actual_method = 'hybrid_reject' if method == 'hybrid_gap' and dataset == 'old_geneval' else method
            values = [100 * math.sqrt(c['equal_source_macro_mse'][actual_method]) for c in cells]
            axis.plot(budgets, values, color=color, marker='o', linewidth=2, linestyle='--' if method == 'targeted_replace_only' else '-', label=name)
        axis.set(xticks=budgets, xlabel='Reviews per generator', ylabel='sqrt(mean source MSE), percentage points', title=title)
        axis.set_ylim(bottom=0)
        axis.grid(axis='y', alpha=.18)
    axes[0, 0].legend(frameon=False, fontsize=9, loc='upper right')

    selected = {(d['source'], d['method']): d for d in a['designs'] if d['dataset'] == 'geneval2' and d['variant'] == 'recent_gm' and d['fraction'] == .1}
    x = np.arange(2)
    sources = ['sdxl', 'qwen_image']
    labels_ci = ['Approx. t: uniform', 'Approx. t: targeted + random', 'Hoeffding: both designs']
    colors_ci = [colors[2], colors[3], colors[1]]
    for index, (name, color) in enumerate(zip(labels_ci, colors_ci)):
        method = 'hybrid_gap' if index == 1 else 'uniform_residual'
        interval = 'conservative_hoeffding' if index == 2 else 'approx_t'
        positions = x + (index - 1) * .25
        coverage = [100 * selected[(s, method)][interval]['coverage'] for s in sources]
        width = [100 * selected[(s, method)][interval]['mean_width'] for s in sources]
        axes[1, 0].bar(positions, coverage, .25, color=color, label=name)
        axes[1, 1].bar(positions, width, .25, color=color)
        for pos, value in zip(positions, coverage):
            axes[1, 0].text(pos, value + 1, f'{value:.1f}', ha='center', fontsize=9)
        for pos, value in zip(positions, width):
            axes[1, 1].text(pos, value + 1, f'{value:.1f}', ha='center', fontsize=9)
    axes[1, 0].axhline(95, linestyle='--', color='#666666', linewidth=1)
    axes[1, 0].set(xticks=x, xticklabels=['SDXL', 'Qwen-Image'], ylim=(0, 122), ylabel='Replay coverage (%)', title='C  Nominal 95% intervals: coverage')
    axes[1, 0].legend(frameon=False, fontsize=8, loc='upper center', bbox_to_anchor=(.5, -.13), ncol=3)
    axes[1, 1].set(xticks=x, xticklabels=['SDXL', 'Qwen-Image'], ylim=(0, 105), ylabel='Average interval width (percentage points)', title='D  Coverage must be read with width')
    fig.suptitle('Finite-budget benchmark score correction', fontsize=17, y=.97)
    fig.subplots_adjust(left=.075, right=.98, top=.89, bottom=.18, hspace=.38, wspace=.23)
    fig.text(.075, .075, 'Exact design risk on fixed known-label pools; 10,000 randomized replays for coverage. GenEval2 main budget: 7 reviews per source (14 total).', fontsize=10)
    fig.text(.075, .04, 'Hybrid uses 3 targeted + 4 random reviews per source. Approximate t coverage is not guaranteed; conservative coverage can be uninformatively wide.', fontsize=9)
    for ext in ['png', 'svg']:
        fig.savefig(args.output / ('geneval-score-correction.' + ext), dpi=180, facecolor='white')
    plt.close(fig)
    public = {k: a[k] for k in ['scope', 'replays', 'macro_comparisons', 'ranking']}
    public['designs'] = [{k: v for k, v in d.items() if k not in ['id', 'target', 'draw_key', 'seed']} for d in a['designs']]
    public.update({'variance_decomposition': read(args.decomposition), 'one_reviewer': True, 'new_human_labels': False,
        'not_new_inference': True, 'individual_labels_indices_and_simulations_excluded': True,
        'analysis_sha256': sha(args.analysis), 'protocol_sha256': a['identity']['protocol_sha256'], 'plotter_sha256': sha(Path(__file__))})
    with (args.output / 'aggregate.json').open('x', encoding='utf-8') as handle:
        json.dump(public, handle, ensure_ascii=False, indent=2)
        handle.write('\n')
    print(json.dumps({'figure': str(args.output / 'geneval-score-correction.png'), 'aggregate_bytes': (args.output / 'aggregate.json').stat().st_size}))


if __name__ == '__main__':
    main()
