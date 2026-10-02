"""Render every exclusion/pool/budget from aggregate results, without labels."""
import csv
import json
from pathlib import Path
import statistics

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = ROOT / 'research/artifacts'
    with (base / 'exploratory_prompt_similarity_metrics.csv').open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    receipt = json.loads((base / 'exploratory_prompt_similarity_bootstrap.json').read_text(encoding='utf-8'))
    lines = ['# Exploratory cross-split prompt-similarity sensitivity', '',
        'Post-reveal analysis, 2026-10-02. Original formal results, calibration and split are unchanged.',
        'Removing test images does not remove possible development-calibration influence or establish a repaired heldout test.',
        'The text audit found ten candidate pairs involving nine test groups; one pair is whitespace/case equivalent.',
        'High text similarity is not proof of semantic equivalence, and the retained pool is not certified duplicate-free.', '',
        'Fixed original methods, alpha0.25, proportional failure stratum, ceil budgets and seeds are reused.',
        'All1890 selections were independently reconstructed before this analysis read labels.',
        'All1890 metric rows and54 observed comparisons were independently checked; all162 metric intervals were independently recomputed.', '',
        '## All recall configurations', '',
        'Recall and random sample-standard-deviation are percentages. Random dispersion across100seeds is not a data-sampling confidence interval.', '',
        '| Exclusion | Pool | Budget % | N | Errors | Disagreement | Complexity | Atomic-only | Discrepancy | Combined | Random mean ± SD |',
        '|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|']
    configurations = list(dict.fromkeys((r['exclusion_rule'], r['pool'], r['fraction']) for r in rows))
    for config in configurations:
        subset = [r for r in rows if (r['exclusion_rule'], r['pool'], r['fraction']) == config]
        deterministic = {r['method']: r for r in subset if r['method'] != 'random'}
        random_values = [100*float(r['error_recall']) for r in subset if r['method'] == 'random']
        first = subset[0]
        values = [f"{100*float(deterministic[m]['error_recall']):.2f}" for m in ('disagreement','complexity','atomic_only','discrepancy','combined')]
        lines.append('| ' + ' | '.join([config[0], config[1], f'{100*float(config[2]):g}', first['pool_size'], first['error_events'], *values,
            f'{statistics.mean(random_values):.2f} ± {statistics.stdev(random_values):.2f}']) + ' |')
    lines += ['', '## All paired recall intervals', '',
        'Differences and95% intervals are percentage points:2000 paired prompt-group bootstrap replicates, seed6910.',
        'Intervals are exploratory and unadjusted; crossing zero is inconclusive, not evidence of equivalence.', '',
        '| Exclusion | Pool | Budget % | A − B | Difference | CI low | CI high |', '|---|---|---:|---|---:|---:|---:|']
    for r in receipt['comparisons']:
        metric = r['metrics']['error_recall']
        lines.append('| ' + ' | '.join([r['exclusion_rule'], r['pool'], f"{100*r['fraction']:g}", r['method_a']+' − '+r['method_b'],
            *[f'{100*metric[k]:.2f}' for k in ('difference_a_minus_b','ci95_low','ci95_high')]]) + ' |')
    lines += ['', 'Full precision, captured error mass, common-error recall and remaining mean error are in',
        '`artifacts/exploratory_prompt_similarity_metrics.csv`; all three bootstrap metrics are in',
        '`artifacts/exploratory_prompt_similarity_bootstrap.json`. No configuration was chosen using these effects.', '']
    output = ROOT / 'research/exploratory_prompt_similarity_results_v1.md'
    with output.open('x', encoding='utf-8') as handle:
        handle.write('\n'.join(lines))
    print(json.dumps(dict(report=str(output), configurations=len(configurations), comparisons=len(receipt['comparisons']))))


if __name__ == '__main__':
    main()
