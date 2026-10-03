"""Check selected section5.7 compute/backend saved-aggregate claims."""
import csv
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def check(text, rows, compute, backend, costs):
    prose=' '.join(text.split('### 5.7 ',1)[1].split('### 5.8 ',1)[0].split())
    fractions=(.05,.1,.2)
    def metric(method,f):
        return next(r for r in rows if r['pool']=='all' and r['method']==method and float(r['budget_fraction'])==f)
    def control(f,pool='all'):
        return next(c for c in compute['comparisons'] if c['pool']==pool and c['fraction']==f and c['method_a']=='call_budget_atomic' and c['method_b']=='call_budget_holistic')
    def interval(c,minus='−'):
        v=c['metrics']['error_recall']
        return f"[{100*v['ci95_low']:.2f},{100*v['ci95_high']:.2f}]".replace('-',minus)
    snippets=['atomic recall is '+ '/'.join(f"{100*float(metric('call_budget_atomic',f)['error_recall']):.2f}" for f in fractions)+'%, versus '+
              '/'.join(f"{100*float(metric('call_budget_holistic',f)['error_recall']):.2f}" for f in fractions)+'%',
              interval(control(.05),'-')+', '+interval(control(.1),'-')+', and '+interval(control(.2),'-')]
    for f in fractions:
        c=control(f,'test_seen_generators')
        v=c['metrics']['error_recall']
        if not(v['ci95_low']<=0<=v['ci95_high']) or c['replicates']!=2000 or c['seed']!=6910:
            raise ValueError('seen interval or bootstrap protocol changed')
    def cost(scope,route):
        return next(r for r in costs if r['pool']=='all' and r['scope']==scope and r['route']==route)
    h=cost('call_control_eligible','extra_holistic_pair')
    a=cost('call_control_eligible','qwen_atomic')
    snippets.extend([f"same {h['image_count']} eligible images",
                     f"{float(h['seconds']):.2f} measured inference seconds, versus {float(a['seconds']):.2f}"])
    comparisons=backend['comparisons']
    keys={(c['threshold'],c['calibration'],c['scope'],c['pool'],c['fraction']) for c in comparisons}
    expected={(t,m,s,p,f) for t in (.1,.5,.9) for m in ('identity','isotonic') for s in ('with_shared_fallback','common_available_only')
              for p in ('all','test_seen_generators','test_heldout_generator') for f in fractions}
    if len(comparisons)!=108 or keys!=expected:
        raise ValueError('backend configuration grid changed')
    def contrast(m,s):
        return next(c for c in comparisons if c['threshold']==.5 and c['calibration']==m and c['scope']==s and c['pool']=='all' and c['fraction']==.1)
    full=contrast('isotonic','with_shared_fallback')
    identity=contrast('identity','with_shared_fallback')
    common=contrast('isotonic','common_available_only')
    val=lambda c:f"{100*c['metrics']['error_recall']['difference_a_minus_b']:.2f}".replace('-','−')
    snippets.extend([f"of {full['union_unavailable_count']} unavailable images",
                     val(full)+' percentage points, CI '+interval(full),
                     '+'+val(identity)+', CI '+interval(identity),
                     f"{common['pool_size']} common-available images, calibrated difference is {val(common)}, CI {interval(common)}",
                     f"yield {len(comparisons)} paired sensitivity comparisons"])
    q=cost('backend_common_available','qwen_atomic')
    g=cost('backend_common_available','gemma_atomic')
    if q['calls']!=g['calls']:
        raise ValueError('common subset call counts differ')
    snippets.append(f"{float(q['seconds']):.2f}/{float(g['seconds']):.2f} seconds for {q['calls']} calls each")
    for s in snippets:
        if s not in prose:
            raise ValueError('backend manuscript mismatch: '+s)
    return len(snippets)


def load_inputs():
    a=ROOT/'research/artifacts'
    def rows(name):
        with (a/name).open(encoding='utf-8',newline='') as handle:
            return list(csv.DictReader(handle))
    def js(name):
        return json.loads((a/name).read_text(encoding='utf-8'))
    return [rows('exploratory_compute_robustness_metrics.csv'),js('exploratory_compute_robustness_bootstrap.json'),
            js('exploratory_backend_sensitivity_bootstrap.json'),rows('exploratory_measured_compute_cost.csv')]


if __name__=='__main__':
    count=check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),*load_inputs())
    print(json.dumps(dict(valid=True,checked_snippets=count,scope='section5.7 selected outcome/cost/grid claims',
                         all_manuscript_numbers_verified=False,bootstrap_recomputed=False)))
