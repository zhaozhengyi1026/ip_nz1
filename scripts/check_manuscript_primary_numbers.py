"""Check primary table and contrast numbers against committed public aggregates."""
import csv
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def check(text, rows, bootstrap):
    names = {'Random, 100-seed mean': 'random_100_seed_mean', 'Disagreement': 'disagreement',
             'Complexity': 'complexity', 'Atomic only': 'atomic_only', 'Discrepancy': 'discrepancy', 'Combined': 'combined'}
    section = text.split('### 5.2 Fixed-budget error discovery')[1].split('### 5.3 Held-out generator')[0]
    checked = 0
    for label, method in names.items():
        match = re.search(r'^\| '+re.escape(label)+r' \| (.*?) \| (.*?) \| (.*?) \|$', section, re.M)
        row = next(r for r in rows if r['pool']=='all' and r['budget_name']=='b10' and r['method']==method)
        if not match:
            raise ValueError('missing manuscript method row: '+label)
        for displayed, metric in zip(match.groups(), ('error_recall','precision','captured_error_mass_fraction')):
            if displayed.replace('**','') != f"{float(row[metric]):.4f}":
                raise ValueError('primary table mismatch: '+label+' '+metric)
            checked += 1
    comparisons = bootstrap['pools']['all']['budgets']['b10']['comparisons']
    for metric, prefix in (('error_recall','Combined minus discrepancy Recall is '),
                          ('captured_error_mass_fraction','and its mass difference is '),
                          ('precision','The precision\ndifference is ')):
        values = comparisons['combined_vs_discrepancy']['metrics'][metric]
        difference = f"{values['difference_a_minus_b']:.4f}"
        interval = f"[{values['ci95_low']:.4f}, {values['ci95_high']:.4f}]"
        if prefix+difference not in text or interval not in section:
            raise ValueError('primary contrast mismatch: '+metric)
        checked += 3
    return checked


def check_holdout_costs(text, rows, bootstrap, costs):
    normalized = ' '.join(text.split())
    holdout = normalized.split('### 5.3 Held-out generator')[1].split('### 5.4 Cost and failure coverage')[0]
    cost_section = normalized.split('### 5.4 Cost and failure coverage')[1].split('### 5.5 Exploratory oracle ceiling')[0]
    checked = 0
    prefixes = {'discrepancy': 'Recall/Precision/Mass of ', 'combined': 'combined achieves ',
                'disagreement': 'disagreement achieves ', 'random_100_seed_mean': 'random means are '}
    for method, prefix in prefixes.items():
        row = next(r for r in rows if r['pool']=='heldout_generator' and r['budget_name']=='b10' and r['method']==method)
        values = '/'.join(f'{float(row[k]):.4f}' for k in ('error_recall','precision','captured_error_mass_fraction'))
        if prefix+values not in holdout:
            raise ValueError('holdout metric mismatch: '+method)
        checked += 3
    comparisons = bootstrap['pools']['heldout_generator']['budgets']['b10']['comparisons']
    for comparison, metric, prefix in (
        ('combined_vs_discrepancy','error_recall','Combined minus discrepancy Recall is '),
        ('combined_vs_discrepancy','captured_error_mass_fraction','mass difference is '),
        ('combined_vs_disagreement','error_recall','Combined minus disagreement improves Recall by '),
        ('combined_vs_disagreement','precision','precision by ')):
        value = comparisons[comparison]['metrics'][metric]
        snippet = f"{prefix}{value['difference_a_minus_b']:.4f} [{value['ci95_low']:.4f}, {value['ci95_high']:.4f}]"
        if snippet not in holdout:
            raise ValueError('holdout contrast mismatch: '+comparison+' '+metric)
        checked += 3
    calls = sum(costs[k]['completed_visual_calls'] for k in ('qwen_holistic','gemma_holistic'))
    seconds = sum(costs[k]['measured_inference_seconds'] for k in ('qwen_holistic','gemma_holistic'))
    atomic, generation = costs['atomic_scoring'], costs['question_generation']
    snippets = [f'{calls:,} visual calls and {seconds:.2f} measured inference seconds',
        f"{atomic['completed_visual_calls']:,} visual calls and {atomic['measured_inference_seconds']:.2f} measured seconds",
        f"{atomic['completed_visual_calls']/calls:.3f} times as many visual calls",
        f"{generation['measured_successful_generation_calls']:,} successful calls and at least {generation['measured_inference_seconds_successful_records']:,.2f}"]
    for snippet in snippets:
        if snippet not in cost_section:
            raise ValueError('cost mismatch: '+snippet)
    return checked+7


def main():
    base = ROOT / 'research/artifacts'
    with (base / 'evalmuse_test_2600_selection_results.csv').open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    bootstrap = json.loads((base / 'evalmuse_test_2600_frozen_comparison_bootstrap.json').read_text(encoding='utf-8'))
    text = (ROOT / 'research/manuscript_v0.md').read_text(encoding='utf-8')
    costs = json.loads((base / 'evalmuse_test_2600_inference_costs.json').read_text(encoding='utf-8'))
    checked = check(text, rows, bootstrap)+check_holdout_costs(text, rows, bootstrap, costs)
    print(json.dumps(dict(valid=True, checked_values=checked,
        scope='sections5.2 primary table/contrasts,5.3 holdout metrics/contrasts,5.4 measured costs',
        all_manuscript_numbers_verified=False, raw_inference_reproduced=False)))


if __name__ == '__main__':
    main()
