"""Check section5.8 selected resource/wrapper numbers against saved tables."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(text, metrics, bootstrap, costs, wrapper):
    prose = ' '.join(text.split('### 5.8 ', 1)[1].split('### 5.9 ', 1)[0].split())
    def row(method, fraction):
        return next(r for r in metrics if r['pool']=='all' and r['method']==method and float(r['fraction'])==fraction)
    def contrast(fraction):
        return next(c['metrics']['error_recall'] for c in bootstrap['comparisons'] if c['pool']=='all' and c['fraction']==fraction and c['method_a']=='atomic_4_call_control' and c['method_b']=='holistic_4_call_control')
    fractions = (.05,.1,.2)
    fmt = lambda x:f'{100*x:.2f}'
    snippets = ['/'.join(fmt(float(row('atomic_4_call_control',f)['error_recall'])) for f in fractions)+'% versus '+
                '/'.join(fmt(float(row('holistic_4_call_control',f)['error_recall'])) for f in fractions)+'%',
                '/'.join('+'+fmt(contrast(f)['difference_a_minus_b']) for f in fractions)+' percentage points',
                '/'.join(f"[{fmt(contrast(f)['ci95_low'])},{fmt(contrast(f)['ci95_high'])}]" for f in fractions)]
    cost = {r['route']:float(r['seconds']) for r in costs if r['pool']=='all' and r['scope']=='all_images'}
    eligible = next(r['image_count'] for r in costs if r['pool']=='all' and r['scope']=='eligible_4_calls' and r['route']=='original_atomic')
    snippets.extend([f'({eligible} images are eligible)',
                     f"{cost['extra_holistic_4']:.2f} s for the four holistic calls and {cost['original_atomic']:.2f} s for original atomic, a ratio of {cost['extra_holistic_4']/cost['original_atomic']:.3f}"])
    comparisons = wrapper['comparisons']
    if len(comparisons)!=108 or any(c['replicates']!=2000 for c in comparisons):
        raise ValueError('wrapper comparison/replicate count changed')
    snippets.append(f'({len(comparisons)} pairs, 2000 bootstrap replicates each)')
    def w(calibration, scope):
        return next(c for c in comparisons if c['threshold']==.1 and c['pool']=='all' and c['fraction']==.1 and c['calibration']==calibration and c['scope']==scope)
    full = [w(m,'with_shared_fallback') for m in ('identity','isotonic')]
    common = [w(m,'common_available_only') for m in ('identity','isotonic')]
    snippets.extend([f"+{fmt(full[0]['metrics']['error_recall']['difference_a_minus_b'])}pp for identity and +{fmt(full[1]['metrics']['error_recall']['difference_a_minus_b'])}pp for isotonic",
                     '/'.join(f"[{fmt(c['metrics']['error_recall']['ci95_low'])},{fmt(c['metrics']['error_recall']['ci95_high'])}]" for c in full),
                     f"On the {common[0]['pool_size']} common-available images",
                     '/'.join(f"[{fmt(c['metrics']['error_recall']['ci95_low'])},{fmt(c['metrics']['error_recall']['ci95_high'])}]" for c in common),
                     f"{full[0]['union_unavailable_count']} question-generation failures unavailable"])
    if len({fmt(c['metrics']['error_recall']['difference_a_minus_b']) for c in common})!=1:
        raise ValueError('common subset map differences no longer equal at displayed precision')
    snippets.append(f"+{fmt(common[0]['metrics']['error_recall']['difference_a_minus_b'])}pp for both maps")
    for s in snippets:
        if s not in prose:
            raise ValueError('resource manuscript mismatch: '+s)
    return len(snippets)


def load_inputs():
    a = ROOT/'research/artifacts'
    def rows(name):
        with (a/name).open(encoding='utf-8', newline='') as handle:
            return list(csv.DictReader(handle))
    def js(name):
        return json.loads((a/name).read_text(encoding='utf-8'))
    return [rows('exploratory_resource_template_metrics.csv'), js('exploratory_resource_template_bootstrap.json'),
            rows('exploratory_resource_template_cost.csv'), js('exploratory_wrapper_sensitivity_bootstrap.json')]


if __name__ == '__main__':
    count = check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'), *load_inputs())
    print(json.dumps(dict(valid=True, checked_snippets=count, scope='section5.8 selected resource/wrapper prose',
                         all_manuscript_numbers_verified=False, raw_data_recomputed=False)))
