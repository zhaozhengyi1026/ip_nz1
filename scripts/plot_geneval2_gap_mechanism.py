"""Aggregate scientific figure; all new controls explicitly post-result."""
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
    for key in ['mechanism', 'budget-audit', 'verification', 'construct', 'output']:
        p.add_argument('--' + key, type=Path, required=True)
    a = p.parse_args()
    read = lambda path: json.loads(path.read_text(encoding='utf-8'))
    sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    data, previous, proof = read(a.mechanism), read(a.budget_audit), read(a.verification)
    assert proof['passed'] and proof['analysis_sha256'] == sha(a.mechanism)
    judges = ['earlier_qwen25_7b', 'recent_qwen3_8b']
    names = ['Qwen2.5', 'Qwen3']
    colors = ['#276080', '#C76A37']
    a.output.mkdir(parents=True, exist_ok=False)
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 11, 'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none'})
    fig, ax = plt.subplots(1, 2, figsize=(13, 5.8))
    x = np.arange(4)
    for ji, judge in enumerate(judges):
        d = data['pools']['primary128'][judge]
        prior = previous['pools']['primary128']['points'][judge + '/0.1']['methods']
        found = [prior['raw_gap']['captured'], prior['rank_gap']['captured'], d['posthoc_controls']['hard_conflict']['captured'], d['posthoc_controls']['yes_then_low_gm']['captured']]
        for i, count in enumerate(found):
            pos = i + (ji - .5) * .36
            ax[0].bar(pos, count, .36, color=colors[ji], hatch='//' if i >= 2 else None, label=names[ji] if i == 0 else None)
            ax[0].text(pos, count + .15, str(count), ha='center', fontsize=10)
    ax[0].set(xticks=x, xticklabels=['Raw gap', 'Rank gap', 'Hard\nconflict*', 'Yes then\nlow GM*'], ylim=(0, 15.3), ylabel='Errors found with 13 reviews', title='A  Direction-aware post hoc controls')
    ax[0].legend(frameon=False, loc='upper left')
    categories = ['raw_only', 'rank_only']
    bars = []
    for judge in judges:
        bars.extend(data['pools']['primary128'][judge]['groups'][c] for c in categories)
    fp = np.array([d['fp'] for d in bars])
    fn = np.array([d['fn'] for d in bars])
    correct = np.array([d['images'] - d['captured'] for d in bars])
    xx = np.arange(4)
    ax[1].bar(xx, fp, .6, color='#B95142', label='FP: hard Yes, human No')
    ax[1].bar(xx, fn, .6, bottom=fp, color='#E1B358', label='FN: hard No, human Yes')
    ax[1].bar(xx, correct, .6, bottom=fp + fn, color='#B7C3C9', label='Hard judgment agrees')
    for i, d in enumerate(bars):
        ax[1].text(i, d['images'] + .2, f"{d['captured']}/{d['images']} errors", ha='center', fontsize=10)
    ax[1].set(xticks=xx, xticklabels=['Qwen2.5\nRaw only', 'Qwen2.5\nRank only', 'Qwen3\nRaw only', 'Qwen3\nRank only'], ylim=(0, 16), ylabel='Images in the exclusive selection sets', title='B  What rank-based selection replaces')
    ax[1].legend(frameon=False, loc='upper left', fontsize=9)
    fig.suptitle('GenEval2 audit gaps: direction and selection target matter', fontsize=15, y=.97)
    fig.subplots_adjust(left=.07, right=.98, top=.83, bottom=.27, wspace=.24)
    fig.text(.07, .12, '* Post-result descriptive controls, not confirmatory competitors. Primary raw-gap vs D interval still crosses zero.', fontsize=10)
    fig.text(.07, .07, 'Same 128 images and one reviewer. Rank-only selections are all hard No; raw-gap novelty or universal superiority is not established.', fontsize=9)
    for ext in ['png', 'svg']:
        fig.savefig(a.output / ('geneval2-gap-mechanism.' + ext), dpi=180, facecolor='white')
    plt.close(fig)
    construct = read(a.construct)
    aggregate = {**data, 'reference_construct': {k: v for k, v in construct.items() if k != 'input_sha256'},
        'mechanism_analysis_sha256': sha(a.mechanism), 'verification_sha256': sha(a.verification),
        'plotter_sha256': sha(Path(__file__)), 'individual_rows_labels_and_selections_not_included': True}
    with (a.output / 'aggregate.json').open('x', encoding='utf-8') as f:
        json.dump(aggregate, f, ensure_ascii=False, indent=2)
        f.write('\n')
    print(json.dumps({'figure': str(a.output / 'geneval2-gap-mechanism.png'), 'aggregate_bytes': (a.output / 'aggregate.json').stat().st_size}))


if __name__ == '__main__':
    main()
