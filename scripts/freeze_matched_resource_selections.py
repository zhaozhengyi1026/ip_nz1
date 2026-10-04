"""Cost-matched fixed selectors; no test labels, fitting or changed audit target."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from calibrate_automatic_features import predict
from matched_resource_prefix import allocate,common_caps


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda:handle.read(8*1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def lines(path):return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def raw_score(calls,atomic):
    if not calls or any(row['status']!='success' or row.get('normalized_yes') is None for row in calls):return None
    if not atomic and len(calls)!=1:raise ValueError('extra judge must have exactly one complete call')
    values=[]
    for row in calls:
        value=row['normalized_yes']
        if isinstance(value,bool) or not isinstance(value,(float,int)) or not math.isfinite(value) or not 0<=value<=1:
            raise ValueError('invalid normalized score')
        if row['expected_answer'] not in ('Yes','No'):raise ValueError('unknown expected answer')
        values.append(value if row['expected_answer']=='Yes' else 1-value)
    return sum(values)/len(values)


def build(cohort,features,blocks,calls,loads,models):
    ids=[r['sample_id'] for r in cohort['samples']]
    if set(features)!=set(ids) or any([r['sample_id'] for r in blocks[p]]!=ids for p in ('atomic','extra_judge')):
        raise ValueError('full input identity/order mismatch')
    channels={phase:{identity:[] for identity in ids} for phase in ('atomic','extra_judge')}
    for phase in channels:
        for row in calls[phase]:channels[phase][row['sample_id']].append(row)
    signals={}
    for identity in ids:
        base=features[identity]
        q,d=float(base['audited_score']),float(base['disagreement'])
        if not 0<=q<=1 or not 0<=d<=1:raise ValueError('base signal outside [0,1]')
        a,j=raw_score(channels['atomic'][identity],True),raw_score(channels['extra_judge'][identity],False)
        signals[identity]=dict(audited_score=q,base_disagreement=d,atomic_mean_raw=a,extra_judge_raw=j,
            atomic_calibrated=None if a is None else predict(models['atomic'],a),
            extra_judge_calibrated=None if j is None else predict(models['extra_judge'],j))
    caps=common_caps(blocks['atomic'],blocks['extra_judge'],loads['atomic'],loads['extra_judge'])
    allocations=[];selections=[]
    pools={'all':ids}
    for row in cohort['samples']:pools.setdefault(row['experiment_pool'],[]).append(row['sample_id'])
    for boundary in ('hot','cold'):
        for fraction in (.25,.5,1.):
            cap=caps[boundary][str(fraction)]
            config=f'{boundary}/{fraction:g}'
            actual={phase:allocate(blocks[phase],cap,loads[phase] if boundary=='cold' else 0.) for phase in blocks}
            rankings={name:{} for name in ('base_disagreement','atomic_discrepancy','extra_discrepancy','combined_atomic','combined_extra')}
            fallback={phase:[] for phase in actual}
            for identity,signal in signals.items():
                d,q=signal['base_disagreement'],signal['audited_score']
                enhanced={}
                for phase,key in [('atomic','atomic_calibrated'),('extra_judge','extra_judge_calibrated')]:
                    available=identity in actual[phase]['acquired_ids'] and signal[key] is not None
                    enhanced[phase]=abs(q-signal[key]) if available else d
                    if not available:fallback[phase].append(identity)
                rankings['base_disagreement'][identity]=d
                rankings['atomic_discrepancy'][identity]=enhanced['atomic']
                rankings['extra_discrepancy'][identity]=enhanced['extra_judge']
                rankings['combined_atomic'][identity]=.25*d+.75*enhanced['atomic']
                rankings['combined_extra'][identity]=.25*d+.75*enhanced['extra_judge']
            allocations.append(dict(config=config,boundary=boundary,resource_fraction=fraction,cap_seconds=cap,
                                    channels=actual,fallback_ids=fallback))
            for pool,members in pools.items():
                for human_fraction in (.05,.10,.20):
                    budget=int(len(members)*human_fraction+.5)
                    chosen={method:sorted(members,key=lambda k:(-scores[k],k))[:budget] for method,scores in rankings.items()}
                    selections.append(dict(config=config,pool=pool,human_fraction=human_fraction,budget=budget,methods=chosen))
    return dict(signals=signals,caps=caps,allocations=allocations,selections=selections,
                fixed_alpha=.25,primary='hot/1 all human10% combined_atomic minus combined_extra error Recall',
                human_labels_read=False,original_target_unchanged=True,
                status='post_reveal_exploratory_cached_acquisition_component_matching',
                fresh_question_generation_cost_measured=False,complete_billed_gpu_budget_matching_claimed=False)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--validation',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--drift',type=Path,required=True)
    args=parser.parse_args()
    drift=json.loads(args.drift.read_text(encoding='utf-8'))
    if (drift.get('drift_computation_complete') is not True or
        drift.get('human_labels_read') is not False or
        drift.get('acquisition_validation_sha256')!=digest(args.validation)):
        raise ValueError('matching label-blind drift report required')
    root=Path('research/artifacts')
    path=root/'matched_resource_test_cohort_2026-10-04.json'
    if digest(path)!='f19321bb50975f56d93869becd68523bdc5b3694f1bf1fae9bb3323b58358bc4':raise ValueError('cohort SHA mismatch')
    cohort=json.loads(path.read_text(encoding='utf-8'))
    receipt=json.loads((args.run/'receipt.json').read_text(encoding='utf-8'))
    validation=json.loads(args.validation.read_text(encoding='utf-8'))
    if receipt['smoke'] is not False or validation['scope']!='full' or validation['complete_acquisition_grid'] is not True:
        raise ValueError('full acquisition validation required')
    if validation['checker_sha256']!=digest('scripts/check_matched_resource_acquisition.py'):
        raise ValueError('independent checker source mismatch')
    files={p.name for p in args.run.iterdir() if p.is_file()}
    if files!=set(validation['input_sha256']):raise ValueError('validated artifact set mismatch')
    for name,expected in validation['input_sha256'].items():
        if Path(name).name!=name or digest(args.run/name)!=expected:raise ValueError('validated artifact bytes changed')
    feature_path=root/'evalmuse_test_2600_calibrated_automatic_features.csv'
    calibration_path=root/'evalmuse_replacement_400_calibration_receipt.json'
    recent_path=root/'expanded_vlm_stage_freeze_2026-10-03.json'
    if digest(feature_path)!='4aff053121cb681e41ac846dc56360b24163992550096eb560231558f58093b9':raise ValueError('original base features changed')
    if digest(calibration_path)!='7b7184df35d9ba5809eff07e009470683420afdf653440fd0e8711b33c3e019f':raise ValueError('frozen calibration changed')
    if digest(recent_path)!='dedb32ed6466a262d55ac70e63e4d543181ee024aff83c83b18703f53f4572f0':raise ValueError('recent calibrator freeze changed')
    with feature_path.open(encoding='utf-8-sig',newline='') as handle:rows=list(csv.DictReader(handle))
    features={r['sample_id']:r for r in rows}
    if len(features)!=2600 or len(rows)!=2600:raise ValueError('base feature identity mismatch')
    models=dict(atomic=json.loads(calibration_path.read_text(encoding='utf-8'))['calibration']['models']['atomic'],
                extra_judge=json.loads(recent_path.read_text(encoding='utf-8'))['models']['qwen38']['calibrator'])
    blocks={phase:lines(args.run/(phase+'_blocks.jsonl')) for phase in ('atomic','extra_judge')}
    calls={phase:lines(args.run/(phase+'_calls.jsonl')) for phase in blocks}
    loads={r['phase']:r['load_seconds'] for r in lines(args.run/'loads.jsonl')}
    result=build(cohort,features,blocks,calls,loads,models)
    result['provenance_sha256']={str(p):digest(p) for p in (path,feature_path,calibration_path,recent_path,args.validation,
        Path(__file__),Path('scripts/matched_resource_prefix.py'),Path('scripts/calibrate_automatic_features.py'))}
    result['acquisition_validation_sha256']=digest(args.validation)
    result['reviewed_drift_sha256']=digest(args.drift)
    with args.output.open('x',encoding='utf-8') as handle:json.dump(result,handle,indent=2)
    print(json.dumps(dict(cost_configurations=len(result['allocations']),selection_cells=len(result['selections']),human_labels_read=False)))


if __name__=='__main__':main()
