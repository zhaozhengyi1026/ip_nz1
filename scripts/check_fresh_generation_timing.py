"""Independent completeness/cost checks; no GPU imports or claim-quality claims."""
import argparse
import ast
import hashlib
import json
import math
from pathlib import Path


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def lines(path):return [json.loads(line) for line in Path(path).read_text(encoding='utf-8').splitlines()]
def nonnegative(value):
    if isinstance(value,bool) or not isinstance(value,(int,float)) or not math.isfinite(value) or value<0:
        raise ValueError('invalid measured time')


def check(groups,calls,identities):
    if [r['prompt_group'] for r in groups]!=identities or len(set(identities))!=len(identities):
        raise ValueError('incomplete or duplicate group grid')
    if [r['call_id'] for r in calls]!=list(range(1,len(calls)+1)):raise ValueError('call sequence mismatch')
    used=[]
    for group in groups:
        records=[c for c in calls if c['prompt_group']==group['prompt_group']]
        if not 1<=len(records)<=4:raise ValueError('invalid group stage count')
        used.extend(r['call_id'] for r in records)
        if records[0]['call_id']!=group['first_call_id'] or records[-1]['call_id']!=group['last_call_id']:
            raise ValueError('group call boundary mismatch')
        for key in ('wall_seconds','diagnostic_seconds','generation_attempt_seconds'):nonnegative(group[key])
        if not math.isclose(group['wall_seconds'],group['diagnostic_seconds']+group['generation_attempt_seconds'],abs_tol=1e-8):
            raise ValueError('group cost decomposition mismatch')
        for call in records:
            nonnegative(call['attempt_seconds'])
            if call['inference_seconds'] is not None:
                nonnegative(call['inference_seconds'])
                if call['inference_seconds']>call['attempt_seconds']+1e-8:raise ValueError('inference exceeds attempt')
            for key in ('input_token_count','generated_token_count'):
                if call[key] is not None and (type(call[key]) is not int or call[key]<0):raise ValueError('invalid tokens')
            if call['generated_token_count'] is not None and call['generated_token_count']>call['max_new_tokens']:
                raise ValueError('token cap exceeded')
            if call['status'] not in ('success','failure'):raise ValueError('invalid call status')
            if call['status']=='failure' and not call.get('error'):raise ValueError('failed attempt missing cause')
        if math.fsum(r['attempt_seconds'] for r in records)>group['generation_attempt_seconds']+1e-6:
            raise ValueError('group omitted attempt cost')
        if group['status']=='success':
            if len(records)!=4 or any(r['status']!='success' for r in records):raise ValueError('partial successful group')
            result=group['result']
            history=[result['claim_generation'],*result['claim_repair_generations'],result['question_generation']]
            if len(history)!=4:raise ValueError('repair history mismatch')
            for trace,saved in zip(records,history):
                for field in ('raw_generation','input_token_count','generated_token_count','inference_seconds'):
                    if trace[field]!=saved[field]:raise ValueError('successful stage differs from trace')
        elif group['status']!='failure' or not group.get('error'):raise ValueError('failed group missing cause')
    if used!=list(range(1,len(calls)+1)):raise ValueError('unattached/interleaved call')
    return dict(groups=len(groups),successful_groups=sum(r['status']=='success' for r in groups),
        failed_groups=sum(r['status']=='failure' for r in groups),actual_stage_attempts=len(calls),
        failed_stage_attempts=sum(r['status']=='failure' for r in calls),
        generation_attempt_seconds=math.fsum(r['generation_attempt_seconds'] for r in groups),
        stage_attempt_seconds=math.fsum(r['attempt_seconds'] for r in calls),
        recorded_inference_seconds=math.fsum(r['inference_seconds'] for r in calls if r['inference_seconds'] is not None),
        inference_time_missing_calls=sum(r['inference_seconds'] is None for r in calls),
        diagnostic_seconds=math.fsum(r['diagnostic_seconds'] for r in groups),
        input_tokens=sum(r['input_token_count'] for r in calls if r['input_token_count'] is not None),
        output_tokens=sum(r['generated_token_count'] for r in calls if r['generated_token_count'] is not None),
        token_metadata_missing_calls=sum(r['input_token_count'] is None or r['generated_token_count'] is None for r in calls))


def main():
    p=argparse.ArgumentParser();p.add_argument('--run',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    receipt=json.loads((args.run/'receipt.json').read_text());load=json.loads((args.run/'load.json').read_text())
    if receipt['human_labels_read'] is not False or receipt['image_inputs_read'] is not False:raise ValueError('invalid scope')
    if sha('scripts/run_fresh_generation_timing.py')!=receipt['runner_sha256']:raise ValueError('runner changed')
    cohort_path=Path('research/artifacts/resource_control_development_cohort_2026-10-04.json')
    if sha(cohort_path)!=receipt['cohort_sha256']:raise ValueError('cohort changed')
    samples=json.loads(cohort_path.read_text())['samples'][:receipt['count']]
    identities=[r['prompt_group'] for r in samples]
    if identities!=receipt['prompt_groups'] or receipt['count'] not in (4,64):raise ValueError('selection mismatch')
    for path,expected in receipt['historical_sources_sha256'].items():
        if sha(path)!=expected:raise ValueError('historical source changed')
    tree=ast.parse(Path('scripts/generate_atomic_claim_questions.py').read_text(encoding='utf-8'))
    templates={n.targets[0].id:ast.literal_eval(n.value) for n in tree.body if isinstance(n,ast.Assign)
        and isinstance(n.targets[0],ast.Name) and n.targets[0].id in ('CLAIM_SYSTEM_PROMPT','CLAIM_REPAIR_SYSTEM_PROMPT','QUESTION_SYSTEM_PROMPT')}
    calls=lines(args.run/'calls.jsonl');groups=lines(args.run/'groups.jsonl')
    expected=[templates[k] for k in ('CLAIM_SYSTEM_PROMPT','CLAIM_REPAIR_SYSTEM_PROMPT','CLAIM_REPAIR_SYSTEM_PROMPT','QUESTION_SYSTEM_PROMPT')]
    for sample in samples:
        traces=[r for r in calls if r['prompt_group']==sample['prompt_group']]
        for index,trace in enumerate(traces):
            if index>=4 or trace['system_prompt']!=expected[index] or trace['max_new_tokens']!=1536:
                raise ValueError('template or token-cap drift')
        if not traces or traces[0]['user_text']!='Text-to-image prompt:\n'+sample['prompt']:raise ValueError('prompt drift')
    result=check(groups,calls,identities);nonnegative(load['load_seconds'])
    result.update(complete_bounded_timing_grid=True,load_seconds=load['load_seconds'],
        human_labels_read=False,semantic_quality_certified=False,full_test_cost_measured=False,
        expansion_timing_gate_passed=result['inference_time_missing_calls']==0 and result['token_metadata_missing_calls']==0,
        input_sha256={p.name:sha(p) for p in args.run.iterdir() if p.is_file()},checker_sha256=sha(__file__))
    with args.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result))


if __name__=='__main__':main()
