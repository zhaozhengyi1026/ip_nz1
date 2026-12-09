"""Aggregate-only scientific figure for the fixed GenEval2 budget audit."""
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
    p.add_argument('--analysis', type=Path, required=True)
    p.add_argument('--verification', type=Path, required=True)
    p.add_argument('--description', type=Path, required=True)
    p.add_argument('--output', type=Path, required=True)
    args = p.parse_args()
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    data = json.loads(args.analysis.read_text(encoding='utf-8'))
    proof = json.loads(args.verification.read_text(encoding='utf-8'))
    assert proof['passed'] and proof['analysis_sha256'] == sha(args.analysis)
    args.output.mkdir(parents=True, exist_ok=False)
    judges = ['earlier_qwen25_7b', 'recent_qwen3_8b']
    names = ['Qwen2.5 (21 errors)', 'Qwen3 (17 errors)']
    colors = ['#276080', '#C76A37']
    methods = ['disagreement', 'low_vqa', 'low_gm', 'raw_gap', 'rank_gap', 'random']
    labels = ['D', 'Low\nVQA', 'Low\nGM', 'Raw\ngap', 'Rank\ngap', 'Random\nexpectation']
    pool = data['pools']['primary128']
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 10, 'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none'})
    fig, axes = plt.subplots(1, 3, figsize=(17.2, 5.7), gridspec_kw={'width_ratios': [1.15, 1.25, 1.]})
    x = np.arange(len(methods))
    for j, judge in enumerate(judges):
        cell = pool['points'][judge + '/0.1']
        counts = [cell['methods'][m].get('captured', cell['methods'][m].get('expected_captured')) for m in methods]
        positions = x + (j - .5) * .35
        axes[0].bar(positions, counts, .35, color=colors[j], label=names[j])
        for px, count in zip(positions, counts):
            axes[0].text(px, count + .18, f'{count:.1f}' if count % 1 else str(int(count)), ha='center', va='bottom', fontsize=9)
    axes[0].set(xticks=x, xticklabels=labels, ylim=(0, 15), ylabel='Reference-relative errors found', title='A  Errors found with 13 reviews')
    axes[0].legend(loc='upper left', frameon=False, fontsize=9)
    axes[0].set_yticks([0, 3, 6, 9, 12])

    ys, rowlabels = [], []
    for j, judge in enumerate(judges):
        for k, method in enumerate(['raw_gap', 'rank_gap']):
            y = 3 - (2 * j + k)
            name = method + '_minus_disagreement'
            prefix = judge + '/0.1'
            point = pool['points'][prefix]['contrasts'][name]['recall'] * 100
            lo, hi = [v * 100 for v in pool['bootstrap']['intervals'][prefix + '/contrast/' + name + '/recall']]
            axes[1].errorbar(point, y, xerr=[[point - lo], [hi - point]], fmt='o', capsize=4, color=colors[j], markersize=6)
            axes[1].text(92, y, f'{point:+.1f}', ha='right', va='center', fontsize=9)
            ys.append(y)
            rowlabels.append(('Qwen2.5' if j == 0 else 'Qwen3') + (' Raw - D' if k == 0 else ' Rank - D'))
    axes[1].axvline(0, color='#808080', linestyle='--', linewidth=1)
    axes[1].set(yticks=ys, yticklabels=rowlabels, xlim=(-45, 95), ylim=(-.55, 3.6), xlabel='Recall difference vs D (percentage points)', title='B  Paired 95% exploratory intervals')
    axes[1].tick_params(axis='y', length=0)

    show = ['disagreement', 'raw_gap', 'rank_gap', 'random']
    xx = np.arange(len(show))
    for j, judge in enumerate(judges):
        cell = pool['points'][judge + '/0.1']
        counts = [cell['methods'][m].get('shared_captured', cell['methods'][m].get('expected_shared_captured')) for m in show]
        positions = xx + (j - .5) * .35
        axes[2].bar(positions, counts, .35, color=colors[j])
        for px, count in zip(positions, counts):
            axes[2].text(px, count + .15, f'{count:.1f}' if count % 1 else str(int(count)), ha='center', va='bottom', fontsize=9)
    axes[2].set(xticks=xx, xticklabels=['D', 'Raw\ngap', 'Rank\ngap', 'Random\nexpectation'], ylim=(0, 13.7), ylabel='Shared errors found (13 total)', title='C  Errors missed by both hard judges')
    axes[2].set_yticks([0, 3, 6, 9, 12])
    fig.suptitle('GenEval2: auditing residual judge errors on the same 128 images', fontsize=15, y=.97)
    fig.subplots_adjust(left=.055, right=.985, top=.82, bottom=.27, wspace=.48)
    fig.text(.055, .105, 'One reviewer; 64 paired prompts; fixed 10% budget = 13 reviews. Raw gap is uncalibrated, not the earlier calibrated L.', fontsize=10)
    fig.text(.055, .057, 'Intervals: 2,000 prompt-cluster bootstraps with reselection. Random bars are exact expectations. No temporal-drift or equal-GPU-cost claim.', fontsize=9, color='#444444')
    for extension in ['png', 'svg']:
        fig.savefig(args.output / ('geneval2-budget-audit.' + extension), dpi=180, facecolor='white')
    plt.close(fig)
    aggregate = {'scope': data['scope'], 'one_reviewer': True, 'new_inference': False, 'raw_gap_is_not_calibrated_L': True,
                 'pools': data['pools'], 'posthoc_description': json.loads(args.description.read_text(encoding='utf-8')),
                 'analysis_sha256': sha(args.analysis), 'protocol_sha256': data['identity']['protocol_sha256'],
                 'plotter_sha256': sha(Path(__file__)), 'individual_labels_and_selections_not_included': True}
    with (args.output / 'aggregate.json').open('x', encoding='utf-8') as handle:
        json.dump(aggregate, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')
    print(json.dumps({'figure': str(args.output / 'geneval2-budget-audit.png'), 'aggregate_bytes': (args.output / 'aggregate.json').stat().st_size}))


if __name__ == '__main__':
    main()
