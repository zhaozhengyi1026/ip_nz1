"""Evaluate all pre-fixed matched-resource cells without changing the audit target."""
import argparse
import json
from pathlib import Path
from evaluate_audit_selection import evaluate, read_unique
from freeze_matched_resource_selections import digest
from matched_resource_bootstrap import Context

METHODS=('base_disagreement','atomic_discrepancy','extra_discrepancy','combined_atomic','combined_extra')
POOLS=('all','test_seen_generators','test_heldout_generator')


def verify_rankings(freeze,features,manifest):
    """Independent reconstruction from acquired identities and calibrated signals."""
    if freeze.get('human_labels_read') is not False or freeze.get('fixed_alpha')!=.25:
        raise ValueError('label-free fixed selector receipt required')
    configs={f'{b}/{f:g}' for b in ('hot','cold') for f in (.25,.5,1.)}
    allocations={r['config']:r for r in freeze['allocations']}
    if len(freeze['allocations'])!=6 or set(allocations)!=configs:
        raise ValueError('allocation grid mismatch')
    if set(freeze['signals'])!=set(features) or set(manifest)!=set(features):
        raise ValueError('signal identity mismatch')
    expected={(c,p,f) for c in configs for p in POOLS for f in (.05,.1,.2)}
    seen=set()
    for cell in freeze['selections']:
        key=(cell['config'],cell['pool'],cell['human_fraction'])
        if key in seen or key not in expected:raise ValueError('selection grid mismatch')
        seen.add(key)
        ids=[k for k in features if cell['pool']=='all' or manifest[k]['experiment_pool']==cell['pool']]
        budget=int(len(ids)*cell['human_fraction']+.5)
        if cell['budget']!=budget or set(cell['methods'])!=set(METHODS):raise ValueError('budget/method mismatch')
        ranks={m:{} for m in METHODS}
        allocation=allocations[cell['config']]
        acquired={p:set(allocation['channels'][p]['acquired_ids']) for p in ('atomic','extra_judge')}
        for identity in ids:
            q=float(features[identity]['audited_score']);d=float(features[identity]['disagreement'])
            signal=freeze['signals'][identity]
            if signal['audited_score']!=q or signal['base_disagreement']!=d:raise ValueError('original target changed')
            ranks['base_disagreement'][identity]=d
            for phase,suffix,field in [('atomic','atomic','atomic_calibrated'),('extra_judge','extra','extra_judge_calibrated')]:
                value=signal[field]
                discrepancy=abs(q-value) if identity in acquired[phase] and value is not None else d
                ranks['atomic_discrepancy' if suffix=='atomic' else 'extra_discrepancy'][identity]=discrepancy
                ranks['combined_'+suffix][identity]=.25*d+.75*discrepancy
        for method,scores in ranks.items():
            if cell['methods'][method]!=sorted(ids,key=lambda k:(-scores[k],k))[:budget]:
                raise ValueError('independent selection reconstruction failed')
    if seen!=expected:raise ValueError('incomplete selection grid')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--selections',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    root=Path('research/artifacts')
    feature_path=root/'evalmuse_test_2600_calibrated_automatic_features.csv'
    if digest(feature_path)!='4aff053121cb681e41ac846dc56360b24163992550096eb560231558f58093b9':raise ValueError('original features changed')
    freeze=json.loads(args.selections.read_text(encoding='utf-8'))
    features=read_unique(feature_path);manifest=read_unique(root/'evalmuse_test_2600_manifest.csv')
    verify_rankings(freeze,features,manifest)
    label_path=root/'evalmuse_test_2600_hidden_labels.csv'
    labels=read_unique(label_path)
    if set(labels)!=set(features):raise ValueError('label membership mismatch')
    contexts={};results=[]
    for pool in POOLS:
        ids=sorted(k for k in features if pool=='all' or manifest[k]['experiment_pool']==pool)
        pf={k:features[k] for k in ids};pl={k:labels[k] for k in ids}
        contexts[pool]=(pf,pl,Context(pf,pl))
    for cell in freeze['selections']:
        pf,pl,context=contexts[cell['pool']]
        observed,sampled=context.selections(cell['methods'])
        endpoints={}
        for method,ids in cell['methods'].items():
            endpoint=evaluate(pf,pl,{k:{} for k in ids},.25,.1)
            endpoint['oracle_remaining_mae']=(endpoint['total_error_mass']-endpoint['captured_error_mass'])/len(pf)
            endpoints[method]=endpoint
        contrasts={}
        for first,second in [('combined_atomic','combined_extra'),('atomic_discrepancy','extra_discrepancy'),
                             ('combined_atomic','base_disagreement'),('combined_extra','base_disagreement')]:
            contrasts[first+' minus '+second]=context.contrast(observed,sampled,first,second)
        allocation=next(a for a in freeze['allocations'] if a['config']==cell['config'])
        strata={}
        for phase,method in [('atomic','combined_atomic'),('extra_judge','combined_extra')]:
            acquired=set(allocation['channels'][phase]['acquired_ids'])
            fallback=set(allocation['fallback_ids'][phase])
            chosen=set(cell['methods'][method])
            strata[phase]={}
            field='atomic_calibrated' if phase=='atomic' else 'extra_judge_calibrated'
            unavailable={k for k in pf if freeze['signals'][k][field] is None}
            for name,members in [('acquired_usable',set(pf)&acquired-fallback),
                                 ('unavailable',unavailable),
                                 ('unacquired_usable',set(pf)-acquired-unavailable),
                                 ('fallback',set(pf)&fallback)]:
                error_ids={k for k in members if abs(float(pf[k]['audited_score'])-float(pl[k]['human_score_01']))>.25}
                strata[phase][name]=dict(images=len(members),selected=len(members&chosen),error_events=len(error_ids),
                    captured_error_events=len(error_ids&chosen),error_recall=len(error_ids&chosen)/len(error_ids) if error_ids else None)
        results.append({k:cell[k] for k in ('config','pool','human_fraction','budget')} | dict(endpoints=endpoints,contrasts=contrasts,strata=strata))
    primary=next(r for r in results if r['config']=='hot/1' and r['pool']=='all' and r['human_fraction']==.1)
    report=dict(status='post_reveal_exploratory_cached_acquisition_components',original_target_unchanged=True,
        selection_sha256=digest(args.selections),labels_sha256=digest(label_path),source_sha256=digest(Path(__file__)),
        independently_reconstructed_id_lists=270,primary=primary['contrasts']['combined_atomic minus combined_extra'],
        primary_metric='error_recall',all_54_cells=results,allocations=freeze['allocations'],
        oracle_remaining_mae_is_selected_error_removed_using_true_labels_not_automatic_correction=True,
        fresh_question_generation_cost_measured=False,complete_billed_gpu_budget_matching_claimed=False)
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(report['primary']['metrics']['error_recall']))


if __name__=='__main__':main()
