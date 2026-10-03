"""Verify fixed failure allocations/IDs across saved methods and random seeds."""
import csv
import json
import math
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def check(freeze,features,manifest):
    by_id={r['sample_id']:r for r in features}
    aliases={'seen_generators':'test_seen_generators','heldout_generator':'test_heldout_generator'}
    shared={}
    entries=freeze.get('selections')
    if entries is None:
        entries=[dict(pool=pool,budget=b['budget'],selected_ids=ids)
                 for pool,p in freeze['pools'].items() for b in p['budgets'].values()
                 for ids in list(b['deterministic'].values())+list(b['random'].values())]
    for e in entries:
        pool=e['pool']
        members={r['sample_id'] for r in manifest if pool=='all' or r['experiment_pool']==aliases.get(pool,pool)}
        failed={sid for sid in members if by_id[sid]['atomic_failure'].lower()=='true'}
        expected=min(len(failed),math.floor(e['budget']*len(failed)/len(members)+.5))
        if e['budget']-expected>len(members)-len(failed):
            expected=e['budget']-(len(members)-len(failed))
        selected=e['selected_ids']
        if len(selected)!=e['budget'] or len(set(selected))!=len(selected) or not set(selected)<=members:
            raise ValueError('invalid selection membership')
        selected_failed=tuple(sid for sid in selected if sid in failed)
        if len(selected_failed)!=expected:
            raise ValueError('failure allocation mismatch')
        key=(pool,e['budget'])
        if key in shared and shared[key]!=selected_failed:
            raise ValueError('failure IDs vary across methods/seeds')
        shared[key]=selected_failed
    return dict(selection_groups=len(entries),pool_budget_configs=len(shared),
                shared_failure_ids_verified=True,failure_rows=sum(r['atomic_failure'].lower()=='true' for r in features))


def main():
    base=ROOT/'research/artifacts'
    def rows(name):
        with (base/name).open(encoding='utf-8',newline='') as handle:
            return list(csv.DictReader(handle))
    results={}
    for study,freeze,features,manifest in [
        ('original','evalmuse_test_2600_selection_freeze.json','evalmuse_test_2600_calibrated_automatic_features.csv','evalmuse_test_2600_manifest.csv'),
        ('followup','fixed_pipeline_followup_selection_freeze.json','fixed_pipeline_followup_calibrated_features.csv','fixed_pipeline_followup_manifest.csv')]:
        results[study]=check(json.loads((base/freeze).read_text(encoding='utf-8')),rows(features),rows(manifest))
    print(json.dumps(dict(valid=True,studies=results,human_labels_read=False,
                         scope='saved selection failure allocation/ID consistency; not unrestricted whole-pool random sampling')))


if __name__=='__main__':
    main()
