"""Independent fixed-grid cost checks; not a matched-cost quality certificate."""
import argparse
import hashlib
import json
import math
from pathlib import Path

IDENTITIES={
 'qwen3vl_atomic':('Qwen/Qwen3-VL-8B-Instruct','0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',4),
 'qwen38_holistic':('Qwen/Qwen3.8-27B','1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0',8),
 'gemma4_holistic':('google/gemma-4-26B-A4B-it','4d7ae4984b7db7de8f8457170b3f1a419ee76d52',8)}


def positive(value):
    return type(value) in (int,float) and math.isfinite(value) and value>0


def validate(cohort,receipt,loads,phase_rows):
    if receipt.get('human_labels_read') is not False or receipt.get('question_generation_cost_measured') is not False:
        raise ValueError('label-free cached-question timing scope required')
    if type(receipt.get('smoke')) is not bool:raise ValueError('explicit timing scope required')
    samples=cohort['samples'][:4] if receipt['smoke'] else cohort['samples']
    if receipt['sample_ids']!=[s['sample_id'] for s in samples]:raise ValueError('fixed sample prefix mismatch')
    if receipt['phases']!={k:list(v) for k,v in IDENTITIES.items()}:raise ValueError('fixed phase identities mismatch')
    if len(loads)!=3 or [r['phase'] for r in loads]!=list(IDENTITIES):raise ValueError('missing/duplicate/ordered load phases')
    if set(phase_rows)!=set(IDENTITIES):raise ValueError('missing or extra phase outputs')
    summaries=[]
    for load in loads:
        phase=load['phase'];model,revision,limit=IDENTITIES[phase]
        if load['status']!='success' or (load['model'],load['revision'])!=(model,revision) or not positive(load['load_seconds']):
            raise ValueError('complete phase requires successful fixed model load')
        if not load['yes_ids'] or not load['no_ids'] or set(load['yes_ids'])&set(load['no_ids']):
            raise ValueError('invalid binary token sets')
        expected={}
        for sample in samples:
            sid=sample['sample_id']
            if phase=='qwen3vl_atomic':
                if sample['atomic_available']:
                    for question in sample['questions']:
                        key=(sid,question['id'])
                        if key in expected:raise ValueError('duplicate frozen question')
                        expected[key]=(True,question['answer'])
                else:expected[(sid,None)]=(False,None)
            else:expected[(sid,None)]=(True,'Yes')
        rows=phase_rows[phase]
        keys=[(r['sample_id'],r['question_id']) for r in rows]
        if len(keys)!=len(expected) or set(keys)!=set(expected):raise ValueError('missing/duplicate/unexpected timing observations')
        attempted=[];successes=[];unavailable=0;malformed=low_mass=0
        for row in rows:
            available,answer=expected[(row['sample_id'],row['question_id'])]
            if row['phase']!=phase or type(row['available']) is not bool or row['available']!=available:
                raise ValueError('timing identity/availability mismatch')
            if not available:
                if row['status']!='unavailable_frozen_question_failure' or not row.get('question_failure'):
                    raise ValueError('unavailable question failure not retained')
                if any(k in row for k in ('attempt_seconds','inference_seconds','normalized_yes')):
                    raise ValueError('unavailable input must not fabricate model measurements')
                unavailable+=1;continue
            if row['expected_answer']!=answer or not positive(row['attempt_seconds']):raise ValueError('expected answer or attempt time mismatch')
            attempted.append(row)
            if row['status']=='failure':
                if not row.get('error'):raise ValueError('failure explanation missing')
                continue
            if row['status']!='success':raise ValueError('unknown attempt status')
            yp,np,mass=(row[k] for k in ('yes_probability','no_probability','yes_no_mass'))
            if not all(type(v) in (int,float) and math.isfinite(v) and 0<=v<=1.000001 for v in (yp,np,mass)):
                raise ValueError('invalid probability')
            if not math.isclose(yp+np,mass,rel_tol=1e-7,abs_tol=1e-9):raise ValueError('binary probability mass mismatch')
            normalized=row['normalized_yes']
            if mass==0:
                if normalized is not None:raise ValueError('zero mass must remain undefined')
            elif type(normalized) not in (int,float) or not math.isclose(normalized,yp/mass,rel_tol=1e-7,abs_tol=1e-9):
                raise ValueError('normalization mismatch')
            if not positive(row['preprocessing_seconds']) or not positive(row['inference_seconds']):raise ValueError('component timing invalid')
            if row['preprocessing_seconds']+row['inference_seconds']>row['attempt_seconds']+1e-6:
                raise ValueError('component times exceed end-to-end attempt')
            if type(row['input_tokens']) is not int or row['input_tokens']<=0 or type(row['output_tokens']) is not int or not 1<=row['output_tokens']<=limit:
                raise ValueError('token counts invalid')
            if type(row['peak_memory_bytes']) is not int or row['peak_memory_bytes']<=0:raise ValueError('memory measurement invalid')
            if not isinstance(row['answer'],str):raise ValueError('raw answer missing')
            malformed+=row['answer'].strip().lower().rstrip('.!') not in ('yes','no')
            low_mass+=mass<.9;successes.append(row)
        summaries.append(dict(phase=phase,cohort_images=len(samples),unavailable_images=unavailable,
            actual_visual_attempts=len(attempted),successes=len(successes),failures=len(attempted)-len(successes),
            load_seconds=load['load_seconds'],attempt_seconds_including_failures=math.fsum(r['attempt_seconds'] for r in attempted),
            successful_preprocessing_seconds=math.fsum(r['preprocessing_seconds'] for r in successes),
            successful_inference_seconds=math.fsum(r['inference_seconds'] for r in successes),
            successful_input_tokens=sum(r['input_tokens'] for r in successes),successful_output_tokens=sum(r['output_tokens'] for r in successes),
            peak_memory_bytes=max((r['peak_memory_bytes'] for r in successes),default=None),
            low_binary_mass_below_09=low_mass,non_binary_answers=malformed))
    return dict(summaries=summaries,complete_timing_grid=True,human_labels_read=False,
        question_generation_cost_measured=False,semantic_quality_certified=False,
        matched_cost_error_recall_comparison_completed=False,failure_tokens_reconstructed=False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    cohort_path=Path('research/artifacts/resource_control_development_cohort_2026-10-04.json')
    read=lambda name:json.loads((args.run/name).read_text(encoding='utf-8'))
    lines=lambda name:[json.loads(line) for line in (args.run/name).read_text(encoding='utf-8').splitlines()]
    receipt=read('receipt.json')
    if receipt['cohort_sha256']!=hashlib.sha256(cohort_path.read_bytes()).hexdigest():raise ValueError('cohort receipt hash mismatch')
    report=validate(json.loads(cohort_path.read_text(encoding='utf-8')),receipt,lines('loads.jsonl'),
                    {phase:lines(phase+'.jsonl') for phase in IDENTITIES})
    report['input_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.run.glob('*.json*')}
    report['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(report,indent=2))


if __name__=='__main__':main()
