"""Check selected section5.11 saved metric/interval/cost prose."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(text, rows, bootstrap, cost):
    prose = ' '.join(text.split('### 5.11 ', 1)[1].split('### 5.12 ', 1)[0].split())
    comparisons = bootstrap['comparisons']
    expected = {(t,m,p,s,f) for t in (.1,.5,.9) for m in ('identity','isotonic')
                for p in ('all','test_seen_generators','test_heldout_generator')
                for s in ('with_shared_fallback','common_available_only') for f in (.05,.1,.2)}
    key = lambda r:(float(r['threshold']),r['calibration'],r['pool'],r['scope'],float(r['fraction']))
    if len(comparisons)!=108 or {key(c) for c in comparisons}!=expected:
        raise ValueError('wording comparison grid changed')
    if len(rows)!=216 or {(key(r),r['method']) for r in rows}!={(k,m) for k in expected for m in ('original','reworded')}:
        raise ValueError('wording metric grid changed')
    def comparison(calibration='isotonic', scope='with_shared_fallback', fraction=.1):
        return next(c for c in comparisons if key(c)==(.5,calibration,'all',scope,fraction))
    def interval(c):
        v = c['metrics']['error_recall']
        return f"[{100*v['ci95_low']:.2f},{100*v['ci95_high']:.2f}]".replace('-', '−')
    def difference(c):
        return f"{100*c['metrics']['error_recall']['difference_a_minus_b']:.2f}pp".replace('-', '−')
    snippets=[]
    for f in (.05,.1,.2):
        values = {r['method']:r for r in rows if key(r)==(.5,'isotonic','all','with_shared_fallback',f)}
        snippets.append(f"{100*float(values['original']['error_recall']):.2f}% versus{100*float(values['reworded']['error_recall']):.2f}%")
        c = comparison(fraction=f)
        snippets.extend([difference(c),interval(c)])
    primary = [c for c in comparisons if c['threshold']==.5 and c['calibration']=='isotonic' and c['scope']=='with_shared_fallback']
    if len(primary)!=9 or any(not(c['metrics']['error_recall']['ci95_low']<=0<=c['metrics']['error_recall']['ci95_high']) for c in primary):
        raise ValueError('nine primary recall intervals crossing zero contradicted')
    full = comparison()
    common = comparison(scope='common_available_only')
    snippets.extend([f"All{len(comparisons)} paired selection configurations",
                     f"{full['union_unavailable_count']} images were union-unavailable",
                     f"common-available subset had{common['pool_size']}",
                     difference(comparison(calibration='identity'))+' '+interval(comparison(calibration='identity')),
                     difference(common)+' '+interval(common)])
    g,v=cost['generation'],cost['visual']
    if cost['human_labels_read'] or v['generated_tokens'] is not None or v['runtime_failures']!=0:
        raise ValueError('cost label-use/token/failure boundary changed')
    if abs(cost['incremental_inference_seconds']-g['inference_seconds']-v['inference_seconds'])>1e-8:
        raise ValueError('incremental cost sum inconsistent')
    snippets.extend([f"Of{g['attempted_groups']} originally available test prompt groups,{g['attempted_groups']-g['new_validation_failures']} passed generation and one failed strict validation;{g['inherited_failed_groups']} inherited failures",
                     f"The{v['images']}-image scoring pass made{v['calls']} calls with no runtime failures",
                     f"generation took{g['inference_seconds']:.2f}s",
                     f"visual scoring took{v['inference_seconds']:.2f}s",
                     f"Their{cost['incremental_inference_seconds']:.2f}s"])
    for snippet in snippets:
        if snippet not in prose:
            raise ValueError('wording manuscript mismatch: '+snippet)
    return len(snippets)


def load_inputs():
    a = ROOT/'research/artifacts'
    with (a/'exploratory_reworded_metrics.csv').open(encoding='utf-8', newline='') as handle:
        rows=list(csv.DictReader(handle))
    return [rows,json.loads((a/'exploratory_reworded_bootstrap.json').read_text(encoding='utf-8')),
            json.loads((a/'exploratory_reworded_test_cost.json').read_text(encoding='utf-8'))]


if __name__ == '__main__':
    count=check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),*load_inputs())
    print(json.dumps(dict(valid=True,checked_snippets=count,scope='section5.11 selected outcomes/cost/grid',
                         question_string_counts_verified=False,all_manuscript_numbers_verified=False,bootstrap_recomputed=False)))
