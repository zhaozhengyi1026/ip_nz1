"""Freeze label-free post-reveal prompt-similarity exclusions and selections."""
import hashlib
import itertools
import json
import math
from pathlib import Path
from evaluate_audit_selection import read_unique
from select_for_audit import read_rows, select

ROOT = Path(__file__).resolve().parents[1]


def main():
    paths = dict(audit=ROOT / 'research/artifacts/cross_split_prompt_similarity_audit.json',
                 features=ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
                 manifest=ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
                 protocol=ROOT / 'research/prompt_similarity_sensitivity_protocol_v1.md')
    audit = json.loads(paths['audit'].read_text(encoding='utf-8'))
    if audit['human_labels_read'] is not False or audit['split_modified'] is not False:
        raise ValueError('label-free diagnostic required')
    if audit['source_sha256'][paths['manifest'].name] != hashlib.sha256(paths['manifest'].read_bytes()).hexdigest():
        raise ValueError('audited test manifest changed')
    rows, manifest = read_rows(paths['features']), read_unique(paths['manifest'])
    if len(rows) != 2600 or {r['sample_id'] for r in rows} != set(manifest):
        raise ValueError('full test membership required')
    exclusions = dict(equivalent_only=sorted({p['test_group'] for p in audit['pairs'] if p['whitespace_case_equivalent']}),
                      all_similarity_candidates=sorted({p['test_group'] for p in audit['pairs']}))
    selections = []
    methods = [(m,6910) for m in ('disagreement','complexity','atomic_only','discrepancy','combined')]
    methods += [('random',s) for s in range(6910,7010)]
    for rule, pool, fraction in itertools.product(exclusions,('all','test_seen_generators','test_heldout_generator'),(.05,.1,.2)):
        subset = [r for r in rows if manifest[r['sample_id']]['prompt_group'] not in exclusions[rule]
                  and (pool=='all' or manifest[r['sample_id']]['experiment_pool']==pool)]
        budget = math.ceil(len(subset)*fraction)
        for method, seed in methods:
            selected = select(subset,method,budget,seed,.25)
            selections.append(dict(exclusion_rule=rule,pool=pool,fraction=fraction,method=method,seed=seed,
                                   budget=budget,pool_ids=[r['sample_id'] for r in subset],
                                   selected_ids=[r['sample_id'] for r in selected]))
    receipt = dict(analysis_status='post_reveal_exploratory_prompt_similarity_sensitivity',
                   human_labels_read=False,original_split_modified=False,exclusions=exclusions,
                   source_sha256={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()},
                   implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),selections=selections)
    with (ROOT / 'Temp/prompt-similarity-selection-freeze.json').open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2)
    print(json.dumps(dict(selection_groups=len(selections),excluded_groups={k:len(v) for k,v in exclusions.items()},human_labels_read=False)))


if __name__ == '__main__':
    main()
