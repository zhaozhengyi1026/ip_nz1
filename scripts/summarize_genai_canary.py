"""Summarize measured interface outputs, not accuracy or complete-cost superiority."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--generation-run',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():raise FileExistsError(args.output)
    load=lambda p:json.loads(p.read_text(encoding='utf-8'))
    phases={}
    for name in ('qwen-holistic','gemma-holistic','qwen-atomic'):
        artifact=load(args.run/(name+'.json'))
        rows=artifact['results']
        calls=[q for r in rows for q in r['questions']] if name=='qwen-atomic' else rows
        masses=[r['yes_no_total_probability_mass'] for r in calls]
        times=[r['inference_seconds'] for r in calls]
        if any(not math.isfinite(x) or x<0 for x in masses+times):raise ValueError('invalid measurement')
        phases[name]=dict(rows=len(rows),runtime_failures=len(artifact['failures']),calls=len(calls),
                          unavailable_rows=sum(r.get('atomic_mean_raw',0) is None for r in rows),
                          minimum_binary_mass=min(masses) if masses else None,
                          inference_seconds=math.fsum(times),load_seconds=artifact['load_seconds'])
        if name!='qwen-atomic':
            phases[name].update(repeat_difference=artifact['determinism_repeat']['absolute_difference'],
                                batch_maximum_difference=artifact['batch_consistency']['maximum_absolute_difference'])
    stages=[json.loads(line) for line in (args.run/'stages.jsonl').read_text(encoding='utf-8').splitlines()]
    generation=[json.loads(line) for line in (args.generation_run/'stages.jsonl').read_text(encoding='utf-8').splitlines()]
    question=load(args.run/'questions.json')
    if (args.run/'questions.json').read_bytes()!=(args.generation_run/'questions.json').read_bytes():
        raise ValueError('reused question bytes changed')
    report=dict(status='completed_development_interface_canary',job=644247,generation_job=644184,
                question_groups_successful=len(question['records']),question_groups_failed=len(question['failures']),
                phases=phases,scoring_stage_wall_seconds=math.fsum(r['wall_seconds'] for r in stages),
                generation_stage_wall_seconds=math.fsum(r['wall_seconds'] for r in generation),
                wall_boundaries_include_load_and_process_startup=True,
                billing_job_elapsed_seconds={'644152':55,'644184':142,'644247':136},
                semantic_quality_certified=False,human_rating_values_read=False,
                complete_production_cost_superiority_claimed=False,extra_judge_run=False,
                input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.run.iterdir() if p.is_file()},
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with args.output.open('x',encoding='utf-8',newline='\n') as handle:json.dump(report,handle,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!='input_sha256'}))


if __name__=='__main__':main()
