"""Check manuscript follow-up result snippets against committed aggregates."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def check(text, rows, bootstrap, costs):
    section=' '.join(text.split('### 5.13 Fixed-pipeline metadata-unused follow-up')[1].split('## 6. Discussion')[0].split())
    primary={r['method']:r for r in rows if r['pool']=='all' and float(r['fraction'])==.1
             and float(r['error_threshold'])==.25 and float(r['agreement_threshold'])==.1 and r['method']!='random'}
    snippets=[]
    for name,prefix in [('disagreement','disagreement captures'),('complexity','complexity'),
                        ('atomic_only','atomic-only'),('discrepancy','discrepancy'),('combined','combined')]:
        r=primary[name]
        recall=f"{100*float(r['error_recall']):.2f}%"
        suffix=' recall' if name=='disagreement' else ''
        extra=' errors' if name=='disagreement' else ''
        snippets.append(f"{prefix}{r['captured_error_events']}{extra} ({recall}{suffix})")
    random=[r for r in rows if r['pool']=='all' and float(r['fraction'])==.1
            and float(r['error_threshold'])==.25 and float(r['agreement_threshold'])==.1 and r['method']=='random']
    assert len(random)==100
    snippets.append(f"Random recall averages{100*sum(float(r['error_recall']) for r in random)/100:.2f}%")
    for c in bootstrap['comparisons']:
        if c['pool']!='all' or c['fraction']!=.1: continue
        for metric in ('error_recall','captured_error_mass_fraction','precision'):
            if c['method_a']=='combined' and metric=='precision': continue
            v=c['metrics'][metric]
            formatted=lambda x:f'{100*x:.2f}'.replace('-','−')
            sign='+' if v['difference_a_minus_b']>=0 else ''
            snippets.append(f"{sign}{formatted(v['difference_a_minus_b'])}pp")
            snippets.append(f"[{formatted(v['ci95_low'])},{formatted(v['ci95_high'])}]")
    snippets.extend([f"contains{primary['combined']['error_events']} large errors",
        f"With a{primary['combined']['budget']}-image budget",
        f"among{primary['combined']['common_error_events']} common-error events",
        f"Production costs are{sum(costs[k]['completed_visual_calls'] for k in ('qwen_holistic','gemma_holistic'))} holistic calls/{sum(costs[k]['measured_inference_seconds'] for k in ('qwen_holistic','gemma_holistic')):.2f}",
        f"{costs['atomic_scoring']['completed_visual_calls']} additional atomic calls/{costs['atomic_scoring']['measured_inference_seconds']:.2f}",
        f"records add{costs['question_generation']['measured_inference_seconds_successful_records']:.2f}",
        f"{costs['atomic_scoring']['atomic_unavailable_rows']} images"])
    for snippet in snippets:
        if snippet not in section: raise ValueError('follow-up manuscript mismatch: '+snippet)
    return len(snippets)


def main():
    artifacts=ROOT/'research/artifacts'
    with (artifacts/'fixed_pipeline_followup_metrics.csv').open(encoding='utf-8',newline='') as handle:
        rows=list(csv.DictReader(handle))
    count=check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),rows,
        json.loads((artifacts/'fixed_pipeline_followup_bootstrap.json').read_text(encoding='utf-8')),
        json.loads((artifacts/'fixed_pipeline_followup_production_costs.json').read_text(encoding='utf-8')))
    print(json.dumps(dict(valid=True,checked_snippets=count,scope='section5.13 primary metrics/contrasts/costs only',
        all_manuscript_numbers_verified=False,raw_inference_reproduced=False)))


if __name__=='__main__': main()
