"""Bounded development timing: cached atomic calls vs extra holistic judges."""
import argparse
import gc
import hashlib
import json
import time
from pathlib import Path

PHASES={
 'qwen3vl_atomic':('Qwen/Qwen3-VL-8B-Instruct','0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',4),
 'qwen38_holistic':('Qwen/Qwen3.8-27B','1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0',8),
 'gemma4_holistic':('google/gemma-4-26B-A4B-it','4d7ae4984b7db7de8f8457170b3f1a419ee76d52',8)}


def plan(samples,phase):
    if phase not in PHASES:raise ValueError('unknown fixed timing phase')
    calls=[]
    for row in samples:
        if phase.endswith('_atomic'):
            if not row['atomic_available']:
                calls.append(dict(sample_id=row['sample_id'],question_id=None,available=False,
                                  question_failure=row['atomic_failure']))
            else:
                for q in row['questions']:
                    calls.append(dict(sample_id=row['sample_id'],question_id=q['id'],available=True,
                        text='Answer the following question about the image. Answer Yes or No. '+q['question'],
                        expected_answer=q['answer']))
        else:
            calls.append(dict(sample_id=row['sample_id'],question_id=None,available=True,
                text='Does this image accurately match the following description? Answer only Yes or No. Description: '+row['prompt'],
                expected_answer='Yes'))
    return calls


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    cohort_path=Path('research/artifacts/resource_control_development_cohort_2026-10-04.json')
    cohort_sha=hashlib.sha256(cohort_path.read_bytes()).hexdigest()
    if cohort_sha!='9cdab71778e39f4b916b74f239528ba3dd0d6d258c979dce3cce7f874b728263':
        raise ValueError('frozen cohort mismatch')
    cohort=json.loads(cohort_path.read_text(encoding='utf-8'))
    samples=cohort['samples'][:4] if args.smoke else cohort['samples']
    image_root=Path('data/evalmuse_replacement_400/images')
    lookup={r['sample_id']:r for r in samples}
    for row in samples:
        relative=Path(row['img_path'].replace('\\','/'))
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('unsafe image path')
        if hashlib.sha256((image_root/relative).read_bytes()).hexdigest()!=row['image_sha256']:
            raise ValueError('image provenance mismatch')
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/'receipt.json').write_text(json.dumps(dict(cohort_sha256=cohort_sha,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),sample_ids=list(lookup),
        smoke=args.smoke,human_labels_read=False,question_generation_cost_measured=False,
        semantic_quality_certified=False,phases=PHASES),indent=2),encoding='utf-8')
    import torch,transformers
    from PIL import Image
    from transformers import AutoProcessor,Qwen3VLForConditionalGeneration,Qwen3_5ForConditionalGeneration,Gemma4ForConditionalGeneration
    classes={'qwen3vl_atomic':Qwen3VLForConditionalGeneration,'qwen38_holistic':Qwen3_5ForConditionalGeneration,
             'gemma4_holistic':Gemma4ForConditionalGeneration}
    torch.manual_seed(6910)
    for phase,(model_id,revision,limit) in PHASES.items():
        started=time.perf_counter()
        try:
            processor=AutoProcessor.from_pretrained(model_id,revision=revision)
            model=classes[phase].from_pretrained(model_id,revision=revision,dtype=torch.bfloat16,device_map='cuda:0',
                **({'experts_implementation':'eager'} if phase=='gemma4_holistic' else {})).eval()
            torch.cuda.synchronize()
        except Exception as error:
            with (args.output/'loads.jsonl').open('a',encoding='utf-8') as handle:
                handle.write(json.dumps(dict(phase=phase,status='failure',error=repr(error),
                    load_seconds=time.perf_counter()-started))+'\n')
            raise
        variants={s:processor.tokenizer.encode(s,add_special_tokens=False) for s in ('Yes',' yes','YES','No',' no','NO')}
        yes=sorted({ids[0] for s,ids in variants.items() if s.lower().strip()=='yes' and len(ids)==1})
        no=sorted({ids[0] for s,ids in variants.items() if s.lower().strip()=='no' and len(ids)==1})
        if not yes or not no or set(yes)&set(no):raise ValueError('binary token sets invalid')
        with (args.output/'loads.jsonl').open('a',encoding='utf-8') as handle:
            handle.write(json.dumps(dict(phase=phase,status='success',model=model_id,revision=revision,
                load_seconds=time.perf_counter()-started,yes_ids=yes,no_ids=no,variants=variants,
                torch=torch.__version__,transformers=transformers.__version__,gpu=torch.cuda.get_device_name(0)))+'\n')
        with (args.output/(phase+'.jsonl')).open('x',encoding='utf-8') as handle:
            for call in plan(samples,phase):
                result={k:v for k,v in call.items() if k!='text'}
                result['phase']=phase
                if not call['available']:
                    result['status']='unavailable_frozen_question_failure'
                    handle.write(json.dumps(result)+'\n');handle.flush();continue
                started=time.perf_counter()
                try:
                    row=lookup[call['sample_id']]
                    with Image.open(image_root/row['img_path'].replace('\\','/')) as image:
                        messages=[{'role':'user','content':[{'type':'image','image':image.convert('RGB')},
                                                          {'type':'text','text':call['text']}]}]
                        inputs=processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,
                            enable_thinking=False,return_dict=True,return_tensors='pt').to(model.device)
                    torch.cuda.synchronize()
                    result['preprocessing_seconds']=time.perf_counter()-started
                    torch.cuda.reset_peak_memory_stats()
                    generation_started=time.perf_counter()
                    with torch.inference_mode():
                        generated=model.generate(**inputs,max_new_tokens=limit,do_sample=False,
                            return_dict_in_generate=True,output_scores=True)
                    torch.cuda.synchronize()
                    probs=torch.softmax(generated.scores[0][0].float(),dim=-1)
                    yp,np=probs[yes].sum().item(),probs[no].sum().item()
                    result.update(status='success',yes_probability=yp,no_probability=np,yes_no_mass=yp+np,
                        normalized_yes=yp/(yp+np) if yp+np>0 else None,
                        input_tokens=int(inputs['input_ids'].shape[-1]),
                        output_tokens=int(generated.sequences.shape[-1]-inputs['input_ids'].shape[-1]),
                        answer=processor.tokenizer.decode(generated.sequences[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True),
                        inference_seconds=time.perf_counter()-generation_started,
                        peak_memory_bytes=torch.cuda.max_memory_allocated())
                except Exception as error:
                    result.update(status='failure',error=repr(error))
                result['attempt_seconds']=time.perf_counter()-started
                handle.write(json.dumps(result)+'\n');handle.flush()
                print(json.dumps({k:result[k] for k in ('phase','sample_id','status','attempt_seconds')}),flush=True)
                if result['status']=='failure' and any(s in result['error'].lower() for s in ('out of memory','device-side assert','illegal memory access')):
                    raise RuntimeError('fatal GPU failure; completed attempts retained')
        del model,processor
        # Do not retain the previous phase's output or CUDA inputs during next load.
        for name in ('generated','inputs','probs'):
            if name in locals():
                if name=='generated':del generated
                elif name=='inputs':del inputs
                else:del probs
        gc.collect();torch.cuda.empty_cache()


if __name__=='__main__':main()
