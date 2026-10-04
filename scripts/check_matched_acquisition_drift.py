"""Machine-score replay differences, without labels or changed audit targets."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import numpy as np


def digest(path):
    h=hashlib.sha256()
    with Path(path).open('rb') as handle:
        for chunk in iter(lambda:handle.read(8*1024*1024),b''):h.update(chunk)
    return h.hexdigest()


def lines(path):return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def differences(pairs):
    if not pairs:return dict(comparisons=0,max_absolute_difference=None,mean_absolute_difference=None,top_cases=[])
    values=np.array([abs(float(new)-float(old)) for identity,old,new in pairs])
    if not np.isfinite(values).all():raise ValueError('nonfinite replay difference')
    return dict(comparisons=len(pairs),max_absolute_difference=float(values.max()),
        mean_absolute_difference=float(values.mean()),median_absolute_difference=float(np.median(values)),
        counts_above={str(t):int((values>t).sum()) for t in (1e-6,1e-4,.01,.1)},
        top_cases=[dict(identity=identity,old=old,new=new,absolute_difference=abs(new-old))
                   for identity,old,new in sorted(pairs,key=lambda r:(-abs(r[2]-r[1]),r[0]))[:10]])


def compare(cohort,atomic_old,extra_old,atomic_new,extra_new):
    members={r['sample_id']:r for r in cohort['samples']}
    old={r['sample_id']:r for r in atomic_old['results']}
    extra={r['sample_id']:r for r in extra_old}
    if len(old)!=len(atomic_old['results']) or len(extra)!=len(extra_old) or set(old)!=set(members) or set(extra)!=set(members):
        raise ValueError('historical machine identity grid mismatch')
    old_calls={}
    for identity,row in old.items():
        for question in row['questions']:
            key=(identity,question['id'])
            if key in old_calls:raise ValueError('duplicate historical atomic question')
            old_calls[key]=question
    expected={(r['sample_id'],q['id']) for r in members.values() for q in r['questions']}
    new={(r['sample_id'],r['question_id']):r for r in atomic_new}
    fresh={r['sample_id']:r for r in extra_new}
    if set(old_calls)!=expected or set(new)!=expected or len(new)!=len(atomic_new) or set(fresh)!=set(members) or len(fresh)!=len(extra_new):
        raise ValueError('new/historical acquisition membership mismatch')
    atomic_pairs=[];extra_pairs=[];mean_pairs=[];token_changes={'atomic':0,'extra_judge':0}
    unsuccessful={'atomic':0,'extra_judge':0};by_id={k:[] for k in members}
    for key,row in new.items():
        previous=old_calls[key]
        if row['expected_answer']!=previous['answer']:raise ValueError('expected-answer drift')
        if row['status']!='success' or row['normalized_yes'] is None:unsuccessful['atomic']+=1;continue
        atomic_pairs.append((key[0]+'/'+key[1],previous['normalized_yes_probability'],row['normalized_yes']))
        token_changes['atomic']+=row['input_tokens']!=previous['input_token_count']
        by_id[key[0]].append(row['normalized_yes'] if row['expected_answer']=='Yes' else 1-row['normalized_yes'])
    for identity,row in fresh.items():
        if row['status']!='success' or row['normalized_yes'] is None:unsuccessful['extra_judge']+=1;continue
        previous=extra[identity]
        extra_pairs.append((identity,previous['normalized_yes'],row['normalized_yes']))
        token_changes['extra_judge']+=row['input_tokens']!=previous['input_tokens']
    for identity,values in by_id.items():
        if len(values)==len(members[identity]['questions']) and values:
            mean_pairs.append((identity,old[identity]['atomic_mean_raw'],sum(values)/len(values)))
    return dict(drift_computation_complete=True,human_labels_read=False,original_target_unchanged=True,
                atomic_question_probabilities=differences(atomic_pairs),atomic_image_means=differences(mean_pairs),
                extra_judge_probabilities=differences(extra_pairs),input_token_count_changes=token_changes,
                unsuccessful_new_calls=unsuccessful,independent_accuracy_verified=False,
                score_changes_are_descriptive_not_label_tuned_acceptance_thresholds=True)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--validation',type=Path,required=True);parser.add_argument('--old-extra',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    cohort_path=Path('research/artifacts/matched_resource_test_cohort_2026-10-04.json')
    old_path=Path('research/artifacts/qwen3vl-atomic-test-2600-625151.json')
    if digest(cohort_path)!='f19321bb50975f56d93869becd68523bdc5b3694f1bf1fae9bb3323b58358bc4':raise ValueError('cohort SHA mismatch')
    if digest(old_path)!='eb1a2ddb95c8c4595c3823d837f0abc7395776f5100a0931620e0d122946a8d1':raise ValueError('historical atomic changed')
    if digest(args.old_extra)!='ce36fbcd60b72a7f9dbdd16c6741e6b822a108716f0a5429048bb41dde880e86':raise ValueError('historical extra judge changed')
    validation=json.loads(args.validation.read_text(encoding='utf-8'))
    if validation['scope']!='full' or validation['complete_acquisition_grid'] is not True:raise ValueError('validated full run required')
    for name in ('atomic_calls.jsonl','extra_judge_calls.jsonl','atomic_blocks.jsonl','extra_judge_blocks.jsonl','loads.jsonl','receipt.json'):
        if digest(args.run/name)!=validation['input_sha256'][name]:raise ValueError('validated acquisition metadata changed')
    report=compare(json.loads(cohort_path.read_text(encoding='utf-8')),json.loads(old_path.read_text(encoding='utf-8')),
                   lines(args.old_extra),lines(args.run/'atomic_calls.jsonl'),lines(args.run/'extra_judge_calls.jsonl'))
    report['acquisition_validation_sha256']=digest(args.validation)
    report['input_sha256']={str(p):digest(p) for p in (cohort_path,old_path,args.old_extra,args.run/'atomic_calls.jsonl',args.run/'extra_judge_calls.jsonl')}
    report['source_sha256']=digest(Path(__file__))
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k.endswith('changes') or k=='unsuccessful_new_calls'}))


if __name__=='__main__':main()
