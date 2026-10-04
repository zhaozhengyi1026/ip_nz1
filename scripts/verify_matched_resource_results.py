"""Independent measured-prefix, signal, endpoint and paired-CI verification.

Does not import the acquisition, allocator, selector, evaluator or bootstrap.
Full logits were verified separately on SuperPOD; this checks their SHA-bound
metadata against the frozen selections and all published performance cells.
"""
import argparse
import csv
import hashlib
import json
import math
import random
from pathlib import Path
import numpy as np
from scipy.special import expit


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8'))
def lines(path):return [json.loads(s) for s in Path(path).read_text(encoding='utf-8').splitlines()]
def csv_rows(path):
    with Path(path).open(encoding='utf-8-sig',newline='') as f:rows=list(csv.DictReader(f))
    indexed={r['sample_id']:r for r in rows}
    if len(indexed)!=len(rows):raise ValueError('duplicate CSV ID')
    return indexed


def same(actual,expected):
    if actual is None or expected is None:
        if actual is not expected:raise ValueError('None/value mismatch')
    elif isinstance(expected,(int,float)) and not isinstance(expected,bool):
        if not math.isclose(actual,expected,rel_tol=1e-10,abs_tol=1e-10):
            raise ValueError(f'numeric mismatch: {actual} vs {expected}')
    elif actual!=expected:raise ValueError('identity/status mismatch')


def prefix(blocks,cap,load):
    if load>cap:return dict(visited_ids=[],acquired_ids=[],spent_seconds=0.,unused_seconds=cap,
        load_affordable=False,load_charged_seconds=0.,next_block_cost=None,floating_rounding_adjustment_seconds=0.)
    # Independent cumulative fsum rather than the producer's incremental loop.
    costs=[load];visited=[];acquired=[];next_cost=None
    for block in blocks:
        cumulative=math.fsum(costs+[block['acquisition_seconds']])
        if cumulative-cap>max(1e-12,1e-12*abs(cap)):
            next_cost=block['acquisition_seconds'];break
        costs.append(block['acquisition_seconds']);visited.append(block['sample_id'])
        if block['status']=='success':acquired.append(block['sample_id'])
    spent=min(math.fsum(costs),cap)
    return dict(visited_ids=visited,acquired_ids=acquired,spent_seconds=spent,unused_seconds=cap-spent,
        load_affordable=True,load_charged_seconds=load,next_block_cost=next_cost)


def endpoint(error,common,agreement,selected):
    event=error>.25;captured=event&selected;total=error.sum();mass=error[selected].sum()
    return dict(pool_size=len(error),budget=int(selected.sum()),budget_fraction=float(selected.mean()),
        error_threshold=.25,error_events=int(event.sum()),captured_error_events=int(captured.sum()),
        error_recall=float(captured.sum()/event.sum()) if event.any() else None,
        precision=float(captured.sum()/selected.sum()) if selected.any() else None,
        total_error_mass=float(total),captured_error_mass=float(mass),
        captured_error_mass_fraction=float(mass/total) if total else None,
        unselected_mean_error=float(error[~selected].mean()) if (~selected).any() else None,
        agreement_threshold=.1,agreement_region_size=int(agreement.sum()),
        common_error_events=int(common.sum()),captured_common_error_events=int((common&selected).sum()),
        common_error_recall=float((common&selected).sum()/common.sum()) if common.any() else None,
        oracle_remaining_mae=float((total-mass)/len(error)))


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    root=Path('research/artifacts');validation_path=root/'matched_acquisition_full_check_2026-10-04.json'
    selection_path=root/'matched_resource_selection_freeze_2026-10-04.json'
    evaluation_path=root/'matched_resource_performance_2026-10-04.json'
    validation=read(validation_path);freeze=read(selection_path);report=read(evaluation_path)
    same(sha(validation_path),freeze['acquisition_validation_sha256'])
    same(sha(selection_path),report['selection_sha256'])
    same(sha('scripts/evaluate_matched_resource_selections.py'),report['source_sha256'])
    same(sha(root/'matched_acquisition_drift_2026-10-04.json'),freeze['reviewed_drift_sha256'])
    same(validation['complete_acquisition_grid'],True)
    for name in ('atomic_calls.jsonl','extra_judge_calls.jsonl','atomic_blocks.jsonl','extra_judge_blocks.jsonl','loads.jsonl','receipt.json'):
        same(sha(args.run/name),validation['input_sha256'][name])
    features=csv_rows(root/'evalmuse_test_2600_calibrated_automatic_features.csv')
    manifest=csv_rows(root/'evalmuse_test_2600_manifest.csv');labels=csv_rows(root/'evalmuse_test_2600_hidden_labels.csv')
    same(sha(root/'evalmuse_test_2600_hidden_labels.csv'),report['labels_sha256'])
    same(set(features),set(labels));same(set(features),set(manifest));same(len(features),2600)
    for path,expected in freeze['provenance_sha256'].items():
        if path.startswith('research/artifacts/'):same(sha(path),expected)
    models=dict(atomic=read(root/'evalmuse_replacement_400_calibration_receipt.json')['calibration']['models']['atomic'],
        extra_judge=read(root/'expanded_vlm_stage_freeze_2026-10-03.json')['models']['qwen38']['calibrator'])
    order=[r['sample_id'] for r in read(root/'matched_resource_test_cohort_2026-10-04.json')['samples']]
    same(order,sorted(features,key=lambda k:(hashlib.sha256(('6910|'+k).encode()).hexdigest(),k)))
    blocks={phase:lines(args.run/(phase+'_blocks.jsonl')) for phase in models}
    loads={r['phase']:r['load_seconds'] for r in lines(args.run/'loads.jsonl')}
    checks=0
    for phase,model in models.items():
        calls={k:[] for k in features}
        for row in lines(args.run/(phase+'_calls.jsonl')):calls[row['sample_id']].append(row)
        for identity,rows in calls.items():
            usable=rows and all(r['status']=='success' and r['normalized_yes'] is not None for r in rows)
            value=math.fsum(r['normalized_yes'] if r['expected_answer']=='Yes' else 1-r['normalized_yes'] for r in rows)/len(rows) if usable else None
            field='atomic_mean_raw' if phase=='atomic' else 'extra_judge_raw'
            same(value,freeze['signals'][identity][field])
            same(None if value is None else float(expit(model['intercept']+model['slope']*value)),
                 freeze['signals'][identity]['atomic_calibrated' if phase=='atomic' else 'extra_judge_calibrated'])
            checks+=2
        same([b['sample_id'] for b in blocks[phase]],order)
    for allocation in freeze['allocations']:
        cold=allocation['boundary']=='cold'
        full=[math.fsum(b['acquisition_seconds'] for b in blocks[phase])+(loads[phase] if cold else 0) for phase in models]
        same(min(full)*allocation['resource_fraction'],allocation['cap_seconds'])
        for phase in models:
            actual=prefix(blocks[phase],allocation['cap_seconds'],loads[phase] if cold else 0)
            for key,value in actual.items():same(value,allocation['channels'][phase][key]);checks+=1
            acquired=set(actual['acquired_ids']);field='atomic_calibrated' if phase=='atomic' else 'extra_judge_calibrated'
            same(allocation['fallback_ids'][phase],[k for k in order if k not in acquired or freeze['signals'][k][field] is None]);checks+=1
    cells={(r['config'],r['pool'],r['human_fraction']):r for r in freeze['selections']}
    expected={(f'{b}/{f:g}',pool,h) for b in ('hot','cold') for f in (.25,.5,1.)
              for pool in ('all','test_seen_generators','test_heldout_generator') for h in (.05,.1,.2)}
    same(set(cells),expected);same(len(freeze['selections']),54)
    seen=set();contexts={}
    for result in report['all_54_cells']:
        key=(result['config'],result['pool'],result['human_fraction'])
        if key in seen:raise ValueError('duplicate result cell')
        seen.add(key);cell=cells[key]
        pool=result['pool']
        if pool not in contexts:
            ids=sorted(k for k in features if pool=='all' or manifest[k]['experiment_pool']==pool)
            y=np.array([float(labels[k]['human_score_01']) for k in ids]);q=np.array([float(features[k]['audited_score']) for k in ids])
            s1=np.array([float(features[k]['judge_1_score']) for k in ids]);s2=np.array([float(features[k]['judge_2_score']) for k in ids])
            error=np.abs(q-y);agreement=np.abs(s1-s2)<=.1
            common=agreement&(np.abs(s1-y)>.25)&(np.abs(s2-y)>.25)&((s1-y)*(s2-y)>0)
            groups=sorted({features[k]['prompt_group'] for k in ids})
            group_indices=[[i for i,k in enumerate(ids) if features[k]['prompt_group']==g] for g in groups]
            rng=random.Random(6910)
            draws=np.array([[rng.randrange(len(groups)) for _ in groups] for _ in range(2000)])
            contexts[pool]=(ids,error,agreement,common,group_indices,draws)
        ids,error,agreement,common,group_indices,draws=contexts[pool]
        samples={};observed={}
        for method,chosen in cell['methods'].items():
            selected=np.array([k in set(chosen) for k in ids]);calculated=endpoint(error,common,agreement,selected)
            for name,value in calculated.items():same(value,result['endpoints'][method][name]);checks+=1
            observed[method]=calculated
            # Direct sampled group rows, not the optimized bootstrap weight product.
            matrix=np.array([[(error[ix]>.25).sum(),error[ix].sum(),selected[ix].sum(),
                ((error[ix]>.25)&selected[ix]).sum(),error[ix][selected[ix]].sum()] for ix in group_indices])
            totals=np.array([matrix[row].sum(axis=0) for row in draws])
            with np.errstate(divide='ignore',invalid='ignore'):
                samples[method]=dict(error_recall=totals[:,3]/totals[:,0],precision=totals[:,3]/totals[:,2],
                    captured_error_mass_fraction=totals[:,4]/totals[:,1])
        for name,contrast in result['contrasts'].items():
            first,second=name.split(' minus ')
            for metric,values in contrast['metrics'].items():
                difference=samples[first][metric]-samples[second][metric];valid=np.isfinite(difference)
                bounds=np.quantile(difference[valid],[.025,.975]) if valid.any() else [None,None]
                a,b=observed[first][metric],observed[second][metric]
                expected_values=dict(method_a=a,method_b=b,difference_a_minus_b=a-b if a is not None and b is not None else None,
                    ci95_low=bounds[0],ci95_high=bounds[1],valid_replicates=int(valid.sum()),skipped_replicates=int((~valid).sum()))
                for field,value in expected_values.items():same(value,values[field]);checks+=1
        allocation=next(a for a in freeze['allocations'] if a['config']==result['config'])
        for phase,method in [('atomic','combined_atomic'),('extra_judge','combined_extra')]:
            acquired=set(allocation['channels'][phase]['acquired_ids']);fallback=set(allocation['fallback_ids'][phase])
            field='atomic_calibrated' if phase=='atomic' else 'extra_judge_calibrated'
            unavailable={k for k in ids if freeze['signals'][k][field] is None}
            selected=np.array([k in set(cell['methods'][method]) for k in ids])
            partitions=dict(acquired_usable=set(ids)&acquired-fallback,unavailable=unavailable,
                unacquired_usable=set(ids)-acquired-unavailable,fallback=set(ids)&fallback)
            same(set(partitions),set(result['strata'][phase]))
            for name,members in partitions.items():
                mask=np.array([k in members for k in ids]);events=mask&(error>.25)
                values=dict(images=len(members),selected=int((mask&selected).sum()),error_events=int(events.sum()),
                    captured_error_events=int((events&selected).sum()),
                    error_recall=float((events&selected).sum()/events.sum()) if events.any() else None)
                for field,value in values.items():same(value,result['strata'][phase][name][field]);checks+=1
    same(seen,expected);same(len(report['all_54_cells']),54)
    primary=next(r for r in report['all_54_cells'] if (r['config'],r['pool'],r['human_fraction'])==('hot/1','all',.1))
    same(report['primary'],primary['contrasts']['combined_atomic minus combined_extra'])
    receipt=dict(passed=True,numeric_identity_checks=checks,cost_configurations=6,performance_cells=54,
        bootstrap_replicates=2000,cluster_unit='prompt_group',human_labels_read=True,
        full_logits_rechecked_here=False,full_logits_previously_verified_on_superpod=True,
        source_sha256=sha(__file__),selection_sha256=sha(selection_path),evaluation_sha256=sha(evaluation_path),
        acquisition_validation_sha256=sha(validation_path),fresh_question_generation_cost_measured=False)
    with args.output.open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt))


if __name__=='__main__':main()
