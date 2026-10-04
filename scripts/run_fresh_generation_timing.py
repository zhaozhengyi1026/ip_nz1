"""Bounded original-pipeline generation timing, including failed stages.

Historical source files and questions are never modified. This process replaces
only the generate_json callback to preserve costs before JSON parsing can fail.
No labels or image pixels are read and new questions are not production inputs.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path

COHORT_SHA='9cdab71778e39f4b916b74f239528ba3dd0d6d258c979dce3cce7f874b728263'
SOURCES={'scripts/generate_atomic_claim_questions.py':'7fe2f529cb6f7617611770092251e81a2cd5b440260356ed4aa287e6c4997745',
         'scripts/atomic_claims.py':'6fa1da2bc2ea7a607673c8c1dc5745ea77a18b7e70ea53701533c507dcd62901',
         'scripts/generate_atomic_questions.py':'1202352c6bf40a27e02d5672a9998430dc0f451c6f0fdb33905886104962eff5'}


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def select(cohort,count):
    if count not in (4,64):raise ValueError('only four-group canary or frozen64 scope')
    rows=cohort['samples']
    if len(rows)!=64 or len({r['prompt_group'] for r in rows})!=64:
        raise ValueError('fixed one-image-per-group development cohort required')
    return rows[:count]


def main():
    p=argparse.ArgumentParser();p.add_argument('--count',type=int,choices=(4,64),required=True)
    p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    cohort_path=Path('research/artifacts/resource_control_development_cohort_2026-10-04.json')
    if sha(cohort_path)!=COHORT_SHA:raise ValueError('cohort hash mismatch')
    for path,expected in SOURCES.items():
        if sha(path)!=expected:raise ValueError('historical pipeline source mismatch')
    rows=select(json.loads(cohort_path.read_text(encoding='utf-8')),args.count)
    args.output.mkdir(parents=True,exist_ok=False)
    receipt=dict(scope='development fresh original question-generation attempt costs only',count=args.count,
        prompt_groups=[r['prompt_group'] for r in rows],cohort_sha256=COHORT_SHA,
        historical_sources_sha256=SOURCES,runner_sha256=sha(__file__),human_labels_read=False,image_inputs_read=False,
        historical_question_artifacts_changed=False,full_production_budget_matching_claimed=False,
        model='Qwen/Qwen3-VL-8B-Instruct',revision='0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',
        max_claim_tokens=1536,max_question_tokens=1536,seed=0)
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    import torch
    import transformers
    import generate_atomic_claim_questions as stage
    from transformers import AutoProcessor,Qwen3VLForConditionalGeneration
    torch.manual_seed(0);torch.cuda.manual_seed_all(0)
    started=time.perf_counter()
    processor=AutoProcessor.from_pretrained(receipt['model'],revision=receipt['revision'])
    model=Qwen3VLForConditionalGeneration.from_pretrained(receipt['model'],revision=receipt['revision'],
        dtype=torch.bfloat16,device_map='cuda:0').eval()
    torch.cuda.synchronize()
    (args.output/'load.json').write_text(json.dumps(dict(load_seconds=time.perf_counter()-started,
        gpu=torch.cuda.get_device_name(0),torch_version=torch.__version__,transformers_version=transformers.__version__)),encoding='utf-8')
    active={};sequence=0;diagnostic_seconds=0.

    def measured(model,processor,system_prompt,user_text,max_new_tokens):
        nonlocal sequence,diagnostic_seconds
        sequence+=1;torch.cuda.synchronize();attempt_start=time.perf_counter()
        trace=dict(prompt_group=active['prompt_group'],call_id=sequence,system_prompt=system_prompt,
            user_text=user_text,max_new_tokens=max_new_tokens,status='failure',input_token_count=None,
            generated_token_count=None,raw_generation=None,inference_seconds=None)
        value=None
        try:
            messages=[{'role':'system','content':[{'type':'text','text':system_prompt}]},
                      {'role':'user','content':[{'type':'text','text':user_text}]}]
            inputs=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,
                return_dict=True,return_tensors='pt').to(model.device)
            trace['input_token_count']=int(inputs['input_ids'].shape[-1])
            torch.cuda.synchronize();inference_start=time.perf_counter()
            with torch.inference_mode():
                generated=model.generate(**inputs,max_new_tokens=max_new_tokens,do_sample=False,use_cache=True)
            torch.cuda.synchronize();trace['inference_seconds']=time.perf_counter()-inference_start
            ids=generated[0,inputs['input_ids'].shape[-1]:]
            trace['generated_token_count']=int(ids.shape[-1])
            trace['raw_generation']=processor.tokenizer.decode(ids,skip_special_tokens=True)
            value=stage.parse_json_object(trace['raw_generation'])
            trace['status']='success'
            return dict(value=value,raw_generation=trace['raw_generation'],input_token_count=trace['input_token_count'],
                generated_token_count=trace['generated_token_count'],inference_seconds=trace['inference_seconds'])
        except Exception as error:
            trace['error']=repr(error);raise
        finally:
            trace['attempt_seconds']=time.perf_counter()-attempt_start
            write_start=time.perf_counter()
            with (args.output/'calls.jsonl').open('a',encoding='utf-8') as handle:handle.write(json.dumps(trace)+'\n')
            diagnostic_seconds+=time.perf_counter()-write_start

    stage.generate_json=measured
    for row in rows:
        active['prompt_group']=row['prompt_group'];first_call=sequence+1
        diagnostic_before=diagnostic_seconds;started=time.perf_counter()
        record=dict(prompt_group=row['prompt_group'],prompt=row['prompt'],status='failure',first_call_id=first_call)
        fatal=False
        try:
            record['result']=stage.generate_one(model,processor,row['prompt'],1536,1536)
            record['status']='success'
        except Exception as error:
            record['error']=repr(error)
            fatal=isinstance(error,torch.cuda.OutOfMemoryError) or 'CUDA' in str(error)
        record['wall_seconds']=time.perf_counter()-started
        record['diagnostic_seconds']=diagnostic_seconds-diagnostic_before
        record['generation_attempt_seconds']=record['wall_seconds']-record['diagnostic_seconds']
        record['last_call_id']=sequence
        with (args.output/'groups.jsonl').open('a',encoding='utf-8') as handle:handle.write(json.dumps(record)+'\n')
        print(json.dumps({k:record[k] for k in ('prompt_group','status','generation_attempt_seconds')}),flush=True)
        if fatal:raise RuntimeError('fatal GPU failure recorded; aborting bounded study')


if __name__=='__main__':main()
