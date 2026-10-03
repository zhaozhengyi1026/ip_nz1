"""Validate section5.12 selected prose and complete configuration coverage."""
import csv
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(text, audit, rows, bootstrap):
    section = ' '.join(text.split('### 5.12 ', 1)[1].split('### 5.13 ', 1)[0].split())
    pairs = audit['pairs']
    if len(pairs)!=10 or len({p['test_group'] for p in pairs})!=9 or sum(p['whitespace_case_equivalent'] for p in pairs)!=1:
        raise ValueError('ten/nine/one prompt audit counts changed')
    if audit['human_labels_read'] or audit['split_modified'] or bootstrap['original_split_modified']:
        raise ValueError('audit exposure or original split boundary changed')
    snippets = ['ten high-similarity development/test pairs involving nine test prompt groups, including one whitespace/case-equivalent pair']
    rules = ['equivalent_only', 'all_similarity_candidates']
    primary = []
    for rule in rules:
        primary.append({method: next(r for r in rows if r['exclusion_rule']==rule and r['pool']=='all' and float(r['fraction'])==.1 and r['method']==method)
                        for method in ('discrepancy', 'combined')})
    snippets.extend(['contain'+'/'.join(r['combined']['pool_size'] for r in primary)+' images and'+'/'.join(r['combined']['error_events'] for r in primary)+' large errors',
                     'discrepancy recall is'+'/'.join(f"{100*float(r['discrepancy']['error_recall']):.2f}" for r in primary)+'%',
                     '/'.join(f"{100*float(r['combined']['error_recall']):.2f}" for r in primary)+'%, respectively'])
    configs = {(r['exclusion_rule'], r['pool'], float(r['fraction'])) for r in rows}
    expected = {(rule,pool,fraction) for rule in rules for pool in ('all','test_seen_generators','test_heldout_generator') for fraction in (.05,.1,.2)}
    if configs != expected:
        raise ValueError('configuration grid incomplete or changed')
    for config in configs:
        group = [r for r in rows if (r['exclusion_rule'],r['pool'],float(r['fraction']))==config]
        deterministic = {m:[r for r in group if r['method']==m] for m in ('disagreement','complexity','atomic_only','discrepancy','combined')}
        random = [r for r in group if r['method']=='random']
        if any(len(v)!=1 for v in deterministic.values()) or len(random)!=100 or {int(r['seed']) for r in random}!=set(range(6910,7010)) or len(group)!=105:
            raise ValueError('method/random coverage invalid')
        if float(deterministic['combined'][0]['error_recall']) >= float(deterministic['discrepancy'][0]['error_recall']):
            raise ValueError('combined below discrepancy claim contradicted')
    comparisons = bootstrap['comparisons']
    contrast_pairs = {('combined','discrepancy'),('discrepancy','disagreement'),('discrepancy','atomic_only')}
    contrast_keys = {(c['exclusion_rule'],c['pool'],float(c['fraction']),c['method_a'],c['method_b']) for c in comparisons}
    if contrast_keys != {config+pair for config in expected for pair in contrast_pairs}:
        raise ValueError('paired contrast grid incomplete or changed')
    if len(comparisons)!=54 or any(set(c['metrics']) != {'error_recall','precision','captured_error_mass_fraction'} for c in comparisons):
        raise ValueError('comparison metric coverage changed')
    snippets.extend([f'Across all{len(configs)} exclusion/pool/budget configurations, combined recall remains below discrepancy',
                     'All methods and100random seeds',
                     f'The{len(rows)} metric rows, {len(comparisons)} observed paired comparisons and{sum(len(c["metrics"]) for c in comparisons)} bootstrap metric intervals'])
    for snippet in snippets:
        if snippet not in section:
            raise ValueError('exclusion manuscript mismatch: '+snippet)
    return len(snippets)


def load_inputs():
    a = ROOT/'research/artifacts'
    with (a/'exploratory_prompt_similarity_metrics.csv').open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    return [json.loads((a/'cross_split_prompt_similarity_audit.json').read_text(encoding='utf-8')), rows,
            json.loads((a/'exploratory_prompt_similarity_bootstrap.json').read_text(encoding='utf-8'))]


if __name__ == '__main__':
    count = check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'), *load_inputs())
    print(json.dumps(dict(valid=True, checked_snippets=count, configurations=18,
                         scope='section5.12 selected prose and method/configuration coverage',
                         all_manuscript_numbers_verified=False, bootstrap_recomputed=False)))
