"""Associate review tables with public aggregates and check local document links."""
import csv
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT/'research/artifacts'


def main():
    load = lambda name: json.loads((ART/name).read_text(encoding='utf-8'))
    original = load('evalmuse_test_2600_frozen_comparison_bootstrap.json')['pools']['all']['budgets']['b10']['comparisons']['combined_vs_discrepancy']['metrics']
    follow = next(r for r in load('fixed_pipeline_followup_bootstrap.json')['comparisons']
                  if r['pool']=='all' and r['fraction']==.1 and r['method_a']=='combined' and r['method_b']=='discrepancy')['metrics']
    cached = load('matched_resource_performance_2026-10-04.json')['primary']['metrics']
    component = next(r for r in load('matched_component_increment_posthoc_2026-10-04.json')['all_54_cells']
                     if (r['config'],r['pool'],r['human_fraction'])==('hot/1','all',.1))['combined_atomic_minus_atomic_discrepancy']['metrics']
    external = load('genai_development_pilot_results_2026-10-05.json')['primary']
    interval = lambda r: f"{100*r['difference_a_minus_b']:.2f} [{100*r['ci95_low']:.2f}, {100*r['ci95_high']:.2f}]"
    expected = []
    for design, comparison, metrics in (
        ('Original formal','Combined minus L',original),
        ('Fixed-pipeline follow-up','Combined minus L',follow),
        ('Cached acquisition','Combined atomic minus combined extra',cached),
        ('Cached component diagnostic','Combined atomic minus L',component),
        ('External development','L minus D',external['contrasts']['L minus D']['metrics'])):
        expected.append(f"| {design} | {comparison} | {interval(metrics['error_recall'])} | {interval(metrics['captured_error_mass_fraction'])} |")
    main_path = ROOT/'research/manuscript_review_2026-10-05.md'
    text = main_path.read_text(encoding='utf-8')
    table = (ROOT/'research/core_evidence_2026-10-05.md').read_text(encoding='utf-8')
    for row in expected:
        if row not in text or row not in table:
            raise ValueError('review/evidence contrast association mismatch: '+row)
    with (ART/'evalmuse_test_2600_threshold_sensitivity.csv').open(encoding='utf-8-sig',newline='') as handle:
        rows = list(csv.DictReader(handle))
    for method, label in (('disagreement','D'),('discrepancy','L'),('combined','Combined')):
        row = next(r for r in rows if r['pool']=='all' and r['budget_name']=='b10' and r['method']==method
                   and float(r['error_threshold'])==.25 and float(r['agreement_threshold'])==.1)
        line = f"| Original EvalMuse | {label} | {100*float(row['error_recall']):.2f} | {100*float(row['captured_error_mass_fraction']):.2f} |"
        if line not in text: raise ValueError('original review endpoint mismatch')
    for method, label in (('D','D'),('L','L'),('combined_atomic','Combined atomic')):
        row = external['endpoints'][method]
        line = f"| External GenAI development | {label} | {100*row['error_recall']:.2f} | {100*row['captured_error_mass_fraction']:.2f} |"
        if line not in text: raise ValueError('external review endpoint mismatch')
    cost = load('genai_cost_pilot_measurements_2026-10-05.json')
    for label, key in (('Shared two-holistic baseline','shared_baseline_process_seconds'),
                       ('From-zero atomic increment: generation plus scoring','fresh_atomic_increment_process_seconds'),
                       ('Extra-holistic increment','extra_increment_process_seconds')):
        if f"| {label} | {cost[key]:.3f} |" not in text:
            raise ValueError('review cost mismatch')
    used = {int(v) for bracket in re.findall(r'\[([1-9]\d*(?:,[1-9]\d*)*)\]',text.split('## References')[0]) for v in bracket.split(',')}
    listed = {int(v) for v in re.findall(r'^(\d+)\. ',text.split('## References')[1],re.M)}
    if used != listed: raise ValueError('review citation-number coverage mismatch')
    for document in (main_path,ROOT/'research/core_evidence_2026-10-05.md',ROOT/'research/review_delivery_2026-10-05.md',ROOT/'research/current_status.md'):
        for link in re.findall(r'\]\(([^)]+)\)',document.read_text(encoding='utf-8')):
            if '://' not in link and not link.startswith('#') and not (document.parent/link.split('#')[0]).exists():
                raise ValueError('missing local review link: '+link)
    print(json.dumps(dict(passed=True,contrast_associations=10,endpoint_rows=6,cost_rows=3,
                          citation_ids=len(listed),private_labels_read=False,
                          all_prose_or_references_independently_certified=False)))


if __name__=='__main__':
    main()
