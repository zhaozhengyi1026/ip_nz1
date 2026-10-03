"""Check reported unselected residuals against public frozen metrics."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def check(manuscript,formal_report,followup_report,original,followup):
    texts=[' '.join(t.split()) for t in (manuscript,formal_report,followup_report)]
    original_rows={r['method']:r for r in original if r['pool']=='all' and r['budget_name']=='b10' and r['configuration']=='error_0.25__agreement_0.1'}
    followup_rows={r['method']:r for r in followup if r['pool']=='all' and float(r['fraction'])==.1 and float(r['error_threshold'])==.25 and float(r['agreement_threshold'])==.1 and r['method']!='random'}
    for method in ('random_100_seed_mean','disagreement','complexity','atomic_only','discrepancy','combined'):
        value=f"{float(original_rows[method]['unselected_mean_error']):.4f}"
        if any(value not in t for t in texts[:2]):
            raise ValueError('original residual reporting mismatch: '+method)
    for method in ('disagreement','discrepancy','combined'):
        r=followup_rows[method]
        if abs(float(r['unselected_mean_error'])-(float(r['total_error_mass'])-float(r['captured_error_mass']))/(int(r['pool_size'])-int(r['budget'])))>1e-12:
            raise ValueError('followup residual arithmetic mismatch')
        value=f"{float(r['unselected_mean_error']):.4f}"
        if value not in texts[0] or value not in texts[2]:
            raise ValueError('followup residual reporting mismatch: '+method)
    return 9


def load_inputs():
    def rows(name):
        with (ROOT/'research/artifacts'/name).open(encoding='utf-8',newline='') as handle:
            return list(csv.DictReader(handle))
    return [(ROOT/'research'/name).read_text(encoding='utf-8') for name in
            ('manuscript_v0.md','formal_test_results_v1.md','followup_results_2026-10-03.md')]+[
            rows('evalmuse_test_2600_threshold_sensitivity.csv'),rows('fixed_pipeline_followup_metrics.csv')]


if __name__=='__main__':
    print(json.dumps(dict(valid=True,checked_distinct_values=check(*load_inputs()),
                         scope='reported primary-budget unselected residuals, not whole-pool corrections',
                         all_manuscript_numbers_verified=False)))
