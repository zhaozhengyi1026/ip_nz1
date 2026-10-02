"""Independently reconstruct text-exclusion rankings without select()."""
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
import random

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding='utf-8',newline='') as handle:
        return list(csv.DictReader(handle))


def ranks(values):
    ordered = sorted(values)
    from bisect import bisect_left, bisect_right
    return [(bisect_left(ordered,v)+bisect_right(ordered,v)-1)/2/(len(values)-1)
            if len(values)>1 else 0 for v in values]


def main():
    paths = dict(audit=ROOT / 'research/artifacts/cross_split_prompt_similarity_audit.json',
                 features=ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
                 manifest=ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
                 protocol=ROOT / 'research/prompt_similarity_sensitivity_protocol_v1.md')
    freeze = json.loads((ROOT / 'Temp/prompt-similarity-selection-freeze.json').read_text(encoding='utf-8'))
    if freeze['human_labels_read'] is not False or freeze['original_split_modified'] is not False:
        raise ValueError('freeze status mismatch')
    if freeze['source_sha256'] != {k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in paths.items()}:
        raise ValueError('source hash mismatch')
    audit = json.loads(paths['audit'].read_text(encoding='utf-8'))
    exclusions = dict(equivalent_only=sorted({r['test_group'] for r in audit['pairs'] if r['whitespace_case_equivalent']}),
                      all_similarity_candidates=sorted({r['test_group'] for r in audit['pairs']}))
    if freeze['exclusions'] != exclusions:
        raise ValueError('exclusions changed')
    rows, manifest_rows = read(paths['features']), read(paths['manifest'])
    manifest = {r['sample_id']:r for r in manifest_rows}
    if len(rows)!=2600 or len(manifest)!=2600 or len({r['sample_id'] for r in rows})!=2600 or {r['sample_id'] for r in rows}!=set(manifest):
        raise ValueError('original membership mismatch')
    methods = [(m,6910) for m in ('disagreement','complexity','atomic_only','discrepancy','combined')]+[('random',s) for s in range(6910,7010)]
    required = {(r,p,f,m,s) for r,p,f,(m,s) in itertools.product(exclusions,('all','test_seen_generators','test_heldout_generator'),(.05,.1,.2),methods)}
    seen = set()
    for entry in freeze['selections']:
        key = tuple(entry[k] for k in ('exclusion_rule','pool','fraction','method','seed'))
        if key not in required or key in seen:
            raise ValueError('duplicate or unknown configuration')
        seen.add(key)
        rule,pool,fraction,method,seed = key
        subset = [r for r in rows if manifest[r['sample_id']]['prompt_group'] not in exclusions[rule]
                  and (pool=='all' or manifest[r['sample_id']]['experiment_pool']==pool)]
        budget = math.ceil(len(subset)*fraction)
        if entry['pool_ids'] != [r['sample_id'] for r in subset] or entry['budget'] != budget:
            raise ValueError('pool or budget mismatch')
        failed = [r for r in subset if r['atomic_failure'].lower()=='true']
        available = [r for r in subset if r['atomic_failure'].lower()=='false']
        if len(failed)+len(available)!=len(subset):
            raise ValueError('invalid failure flag')
        failed_budget = min(len(failed),math.floor(budget*len(failed)/len(subset)+.5))
        available_budget = budget-failed_budget
        if available_budget>len(available):
            failed_budget += available_budget-len(available)
            available_budget = len(available)
        if method=='random':
            order = list(range(len(available)))
            random.Random(seed).shuffle(order)
        else:
            if method=='combined':
                first,second = [ranks([float(r[k]) for r in available]) for k in ('disagreement','discrepancy')]
                scores = [.25*a+.75*b for a,b in zip(first,second)]
            else:
                field = {'disagreement':'disagreement','complexity':'complexity','atomic_only':'atomic_risk','discrepancy':'discrepancy'}[method]
                scores = [float(r[field]) for r in available]
            order = sorted(range(len(available)),key=lambda i:(-scores[i],available[i]['sample_id']))
        failed_order = list(range(len(failed)))
        random.Random(6910).shuffle(failed_order)
        selected = [available[i]['sample_id'] for i in order[:available_budget]]+[failed[i]['sample_id'] for i in failed_order[:failed_budget]]
        if selected != entry['selected_ids']:
            raise ValueError('independent selection mismatch')
    if seen!=required:
        raise ValueError('incomplete configuration coverage')
    print(json.dumps(dict(valid=True,selection_groups_verified=len(seen),human_labels_read=False)))


if __name__ == '__main__':
    main()
