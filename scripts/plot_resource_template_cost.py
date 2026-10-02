"""Plot upfront incremental visual cost against frozen error recall."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output-dir', type=Path, default=ROOT / 'research/figures')
    args = parser.parse_args()
    output = args.output_dir
    outputs = [output / ('exploratory_resource_cost_effect' + suffix)
               for suffix in ('.png', '.svg', '.provenance.json')]
    if any(path.exists() for path in outputs):
        raise FileExistsError('figure outputs exist; use a new --output-dir')
    plt.rcParams['svg.hashsalt'] = 'ip_nz1-resource-cost-effect-v1'
    source = ROOT / 'research/artifacts/exploratory_resource_template_cost_effect.csv'
    with source.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    methods = [('original_disagreement', 'Original disagreement', '#64748b'),
               ('holistic_2_call_control', '2 extra holistic, paired', '#d97706'),
               ('holistic_4_call_control', '4 extra holistic, paired', '#7c3aed'),
               ('atomic_2_call_control', 'Atomic, 2-call eligibility', '#0891b2'),
               ('atomic_4_call_control', 'Atomic, 4-call eligibility', '#15803d')]
    fig, axes = plt.subplots(1, 3, figsize=(12, 4), sharey=True)
    for axis, fraction in zip(axes, (.05, .10, .20)):
        for method, label, color in methods:
            match = [r for r in rows if r['pool'] == 'all' and r['method'] == method
                     and float(r['fraction']) == fraction]
            if len(match) != 1:
                raise ValueError('missing or duplicate plot point')
            row = match[0]
            axis.scatter(float(row['upfront_incremental_inference_seconds']),
                         100*float(row['error_recall']), color=color, label=label, s=55)
        axis.set_title(f'{fraction:.0%} human budget')
        axis.set_xlabel('Upfront incremental visual inference (s)')
        axis.grid(alpha=.2)
        axis.set_xlim(-40, 1060)
    axes[0].set_ylabel('Large-error recall (%)')
    handles, labels = axes[0].get_legend_handles_labels()
    fig.legend(handles, labels, loc='lower center', ncol=3, fontsize=8)
    fig.suptitle('Post-reveal exploratory cost–effect points; full test pool')
    fig.text(.5, .14, 'Excludes shared original holistic, loading and question generation; not exact matched compute.',
             ha='center', fontsize=8)
    fig.tight_layout(rect=(0, .18, 1, .93))
    output.mkdir(parents=True, exist_ok=True)
    fig.savefig(output / 'exploratory_resource_cost_effect.png', dpi=180)
    fig.savefig(output / 'exploratory_resource_cost_effect.svg', metadata={'Date': None})
    plt.close(fig)
    receipt = dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   analysis_status='exploratory_post_reveal', point_count=15,
                   uncertainty='point estimates only; paired intervals in bootstrap artifact')
    with (output / 'exploratory_resource_cost_effect.provenance.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
