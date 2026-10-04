"""Independent full-logit, identity-grid and image-block cost audit."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import numpy as np

DEFINITIONS={'atomic':('Qwen/Qwen3-VL-8B-Instruct','0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',4),
             'extra_judge':('Qwen/Qwen3.8-27B','1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0',8)}


def lines(path):return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def positive(value):return not isinstance(value,bool) and isinstance(value,(float,int)) and math.isfinite(value) and value>0


def check(run,cohort):
    receipt=json.loads((run/'receipt.json').read_text(encoding='utf-8'))
    if receipt.get('human_labels_read') is not False or receipt.get('calibration_applied') is not False or type(receipt['smoke']) is not bool:
        raise ValueError('scope receipt mismatch')
    if receipt.get('diagnostic_io_excluded_from_acquisition_cost') is not True:
        raise ValueError('diagnostic accounting boundary mismatch')
    samples=cohort['samples'][:4] if receipt['smoke'] else cohort['samples']
    if receipt['sample_ids']!=[r['sample_id'] for r in samples]:raise ValueError('acquisition order mismatch')
    loads=lines(run/'loads.jsonl')
    if [r['phase'] for r in loads]!=list(DEFINITIONS):raise ValueError('model load order mismatch')
    summaries=[]
    for load,(phase,(model,revision,limit)) in zip(loads,DEFINITIONS.items()):
        if load['status']!='success' or load['model']!=model or load['revision']!=revision or not positive(load['load_seconds']):
            raise ValueError('load identity/status/cost mismatch')
        yes,no=load['yes_ids'],load['no_ids']
        if not yes or not no or len(set(yes))!=len(yes) or len(set(no))!=len(no) or set(yes)&set(no) or any(type(n)is not int or n<0 for n in yes+no):
            raise ValueError('binary token identities invalid')
        variants=load['variants']
        for name,target in [('yes',yes),('no',no)]:
            expected=sorted({ids[0] for text,ids in variants.items() if text.strip().lower()==name and len(ids)==1})
            if target!=expected:raise ValueError('token sets not deduplicated variants')
        blocks=lines(run/(phase+'_blocks.jsonl'));calls=lines(run/(phase+'_calls.jsonl'))
        if [r['sample_id'] for r in blocks]!=[r['sample_id'] for r in samples]:raise ValueError('incomplete block grid')
        expected=[]
        for sample in samples:
            if phase=='atomic':expected.extend((sample['sample_id'],q['id'],q['answer']) for q in sample['questions'])
            else:expected.append((sample['sample_id'],None,'Yes'))
        if [(r['sample_id'],r['question_id'],r['expected_answer']) for r in calls]!=expected:
            raise ValueError('incomplete, duplicate or reordered visual call grid')
        by_id={r['sample_id']:[] for r in samples}
        low=nonbinary=failures=0
        for call in calls:
            by_id[call['sample_id']].append(call)
            if call['phase']!=phase or not positive(call['attempt_seconds']):raise ValueError('call phase/cost invalid')
            if call['status']=='failure':
                if not call.get('error'):raise ValueError('failure trace missing')
                failures+=1;continue
            if call['status']!='success':raise ValueError('unknown call status')
            name=call['logits_file']
            if Path(name).name!=name or not name.startswith(phase+'-'+call['sample_id']+'-') or not name.endswith('.npz'):
                raise ValueError('unsafe logit artifact identity')
            with np.load(run/name,allow_pickle=False) as data:
                if data.files!=['first_token_logits']:raise ValueError('unexpected logit payload')
                logits=data['first_token_logits'].astype(np.float64)
            if logits.ndim!=1 or len(logits)<=max(yes+no) or np.isnan(logits).any() or np.isposinf(logits).any() or not np.isfinite(logits).any():
                raise ValueError('full logits invalid')
            probs=np.exp(logits-logits.max());probs/=probs.sum()
            yp,np_=float(probs[yes].sum()),float(probs[no].sum());mass=yp+np_
            for key,value in [('yes_probability',yp),('no_probability',np_),('yes_no_mass',mass)]:
                if not math.isclose(call[key],value,rel_tol=2e-5,abs_tol=1e-40):raise ValueError('full-logit probability mismatch')
            if mass==0:
                if call['normalized_yes'] is not None:raise ValueError('zero mass normalization invalid')
            elif not math.isclose(call['normalized_yes'],yp/mass,rel_tol=2e-5,abs_tol=2e-7):raise ValueError('normalization invalid')
            if type(call['output_tokens'])is not int or not 1<=call['output_tokens']<=limit or type(call['input_tokens'])is not int or call['input_tokens']<=0:
                raise ValueError('token count mismatch')
            if any(not positive(call[k]) for k in ('preprocessing_seconds','inference_seconds','peak_memory_bytes')):
                raise ValueError('component measurement invalid')
            if call['preprocessing_seconds']+call['inference_seconds']>call['attempt_seconds']+1e-6:raise ValueError('component exceeds attempt')
            low+=mass<.9;nonbinary+=not bool(re.match(r'^(yes|no)\b',call['answer'].strip(),re.I))
        for block,sample in zip(blocks,samples):
            observed=by_id[sample['sample_id']]
            expected_count=len(sample['questions']) if phase=='atomic' else 1
            if block['phase']!=phase or block['image_sha256']!=sample['image_sha256'] or block['planned_calls']!=expected_count or block['completed_calls']!=expected_count:
                raise ValueError('image block provenance/call-count mismatch')
            failed=sum(r['status']=='failure' for r in observed)
            if block['failures']!=failed:raise ValueError('block failure count mismatch')
            status='unavailable_frozen_questions' if not expected_count else 'failure' if failed else 'success'
            if block['status']!=status:raise ValueError('block completeness status mismatch')
            expected_reason=sample['atomic_unavailable_reason'] if phase=='atomic' else None
            if block['unavailable_reason']!=expected_reason:raise ValueError('unavailability reason mismatch')
            total=sum(r['attempt_seconds'] for r in observed)
            if not math.isclose(block['acquisition_seconds'],total,rel_tol=1e-10,abs_tol=1e-10):raise ValueError('block timing sum mismatch')
            if not isinstance(block['diagnostic_seconds'],(float,int)) or not math.isfinite(block['diagnostic_seconds']) or block['diagnostic_seconds']<0:
                raise ValueError('diagnostic cost invalid')
        summaries.append(dict(phase=phase,images=len(samples),visual_calls=len(calls),failures=failures,
            unavailable_images=sum(b['status']=='unavailable_frozen_questions' for b in blocks),load_seconds=load['load_seconds'],
            acquisition_seconds=sum(b['acquisition_seconds'] for b in blocks),diagnostic_seconds=sum(b['diagnostic_seconds'] for b in blocks),
            low_binary_mass_below_09=int(low),non_binary_first_word=int(nonbinary),
            input_tokens=sum(r.get('input_tokens',0) for r in calls),output_tokens=sum(r.get('output_tokens',0) for r in calls)))
    return dict(scope='smoke' if receipt['smoke'] else 'full',complete_acquisition_grid=True,summaries=summaries,
                smoke_expansion_gate_passed=receipt['smoke'] and all(not r['failures'] and not r['non_binary_first_word'] for r in summaries),
                human_labels_read=False,fresh_question_generation_cost_measured=False,matched_resource_performance_completed=False)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True);parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    path=Path('research/artifacts/matched_resource_test_cohort_2026-10-04.json')
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!='f19321bb50975f56d93869becd68523bdc5b3694f1bf1fae9bb3323b58358bc4':raise ValueError('cohort SHA mismatch')
    receipt=json.loads((args.run/'receipt.json').read_text(encoding='utf-8'))
    if receipt['cohort_sha256']!=digest:raise ValueError('receipt cohort SHA mismatch')
    for key,path in [('source_sha256',Path('scripts/run_matched_resource_acquisition.py')),
                     ('protocol_sha256',Path('research/matched_resource_followup_protocol_2026-10-04.md'))]:
        if receipt[key]!=hashlib.sha256(path.read_bytes()).hexdigest():raise ValueError('receipt source SHA mismatch')
    report=check(args.run,json.loads(Path('research/artifacts/matched_resource_test_cohort_2026-10-04.json').read_text(encoding='utf-8')))
    report['input_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.run.iterdir() if p.is_file()}
    report['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!='input_sha256'}))


if __name__=='__main__':main()
