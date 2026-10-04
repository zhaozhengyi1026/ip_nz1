"""Timed full image blocks, historical questions versus one extra holistic judge."""
import argparse
import gc
import hashlib
import json
import time
from pathlib import Path

COHORT_SHA='f19321bb50975f56d93869becd68523bdc5b3694f1bf1fae9bb3323b58358bc4'
PHASES={
 'atomic':('Qwen/Qwen3-VL-8B-Instruct','0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',4),
 'extra_judge':('Qwen/Qwen3.8-27B','1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0',8)}


def calls(row,phase):
    if phase=='atomic':
        if not row['atomic_available']:return []
        return [dict(question_id=q['id'],expected_answer=q['answer'],
                     text='Answer the following question about the image. Answer Yes or No. '+q['question'])
                for q in row['questions']]
    if phase=='extra_judge':
        return [dict(question_id=None,expected_answer='Yes',text='Does this image accurately match the following description? Answer only Yes or No. Description: '+row['prompt'])]
    raise ValueError('unknown fixed phase')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--smoke',action='store_true')
    args=parser.parse_args()
    path=Path('research/artifacts/matched_resource_test_cohort_2026-10-04.json')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=COHORT_SHA:raise ValueError('cohort SHA mismatch')
    cohort=json.loads(path.read_text(encoding='utf-8'))
    samples=cohort['samples'][:4] if args.smoke else cohort['samples']
    root=Path('data/evalmuse_test_2600/images')
    for row in samples:
        relative=Path(row['img_path'].replace('\\','/'))
        if relative.is_absolute() or '..' in relative.parts or hashlib.sha256((root/relative).read_bytes()).hexdigest()!=row['image_sha256']:
            raise ValueError('image input mismatch')
    args.output.mkdir(parents=True,exist_ok=False)
    receipt=dict(cohort_sha256=COHORT_SHA,source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        protocol_sha256=hashlib.sha256(Path('research/matched_resource_followup_protocol_2026-10-04.md').read_bytes()).hexdigest(),
        sample_ids=[r['sample_id'] for r in samples],smoke=args.smoke,phases=PHASES,
        human_labels_read=False,calibration_applied=False,fresh_question_generation_cost_measured=False,
        diagnostic_io_excluded_from_acquisition_cost=True,matched_resource_performance_completed=False)
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    import numpy as np
    import torch,transformers
    from PIL import Image
    from transformers import AutoProcessor,Qwen3VLForConditionalGeneration,Qwen3_5ForConditionalGeneration
    torch.manual_seed(6910)
    classes={'atomic':Qwen3VLForConditionalGeneration,'extra_judge':Qwen3_5ForConditionalGeneration}
    for phase,(model_id,revision,limit) in PHASES.items():
        started=time.perf_counter()
        try:
            processor=AutoProcessor.from_pretrained(model_id,revision=revision)
            model=classes[phase].from_pretrained(model_id,revision=revision,dtype=torch.bfloat16,device_map='cuda:0').eval()
            variants={text:processor.tokenizer.encode(text,add_special_tokens=False) for text in ('Yes',' yes','YES','No',' no','NO')}
            yes=sorted({ids[0] for text,ids in variants.items() if text.strip().lower()=='yes' and len(ids)==1})
            no=sorted({ids[0] for text,ids in variants.items() if text.strip().lower()=='no' and len(ids)==1})
            if not yes or not no or set(yes)&set(no):raise ValueError('binary token sets invalid')
            torch.cuda.synchronize()
            load=dict(phase=phase,status='success',model=model_id,revision=revision,yes_ids=yes,no_ids=no,variants=variants,
                      load_seconds=time.perf_counter()-started,torch=torch.__version__,transformers=transformers.__version__,
                      gpu=torch.cuda.get_device_name(0))
        except Exception as error:
            load=dict(phase=phase,status='failure',error=repr(error),load_seconds=time.perf_counter()-started)
            with (args.output/'loads.jsonl').open('a',encoding='utf-8') as h:h.write(json.dumps(load)+'\n')
            raise
        with (args.output/'loads.jsonl').open('a',encoding='utf-8') as h:h.write(json.dumps(load)+'\n')
        with (args.output/(phase+'_calls.jsonl')).open('x',encoding='utf-8') as output, (args.output/(phase+'_blocks.jsonl')).open('x',encoding='utf-8') as blocks:
            for row in samples:
                planned=calls(row,phase)
                block=dict(sample_id=row['sample_id'],phase=phase,planned_calls=len(planned),completed_calls=0,
                           failures=0,acquisition_seconds=0.,diagnostic_seconds=0.,
                           image_sha256=row['image_sha256'],unavailable_reason=row['atomic_unavailable_reason'] if phase=='atomic' else None)
                if not planned:
                    block['status']='unavailable_frozen_questions'
                    blocks.write(json.dumps(block)+'\n');blocks.flush();continue
                for index,call in enumerate(planned):
                    started=time.perf_counter()
                    result=dict(sample_id=row['sample_id'],phase=phase,question_id=call['question_id'],expected_answer=call['expected_answer'])
                    fatal=False
                    try:
                        with Image.open(root/row['img_path']) as image:
                            messages=[{'role':'user','content':[{'type':'image','image':image.convert('RGB')},{'type':'text','text':call['text']}]}]
                            kwargs=dict(tokenize=True,add_generation_prompt=True,return_dict=True,return_tensors='pt')
                            if phase=='extra_judge':kwargs['enable_thinking']=False
                            inputs=processor.apply_chat_template(messages,**kwargs).to(model.device)
                        torch.cuda.synchronize()
                        preprocessing=time.perf_counter()-started
                        torch.cuda.reset_peak_memory_stats()
                        inference_started=time.perf_counter()
                        with torch.inference_mode():
                            generated=model.generate(**inputs,max_new_tokens=limit,do_sample=False,return_dict_in_generate=True,output_scores=True,use_cache=True)
                        torch.cuda.synchronize()
                        logits=generated.scores[0][0].float()
                        probabilities=torch.softmax(logits,dim=-1)
                        yp,np_=probabilities[yes].sum().item(),probabilities[no].sum().item()
                        result.update(status='success',yes_probability=yp,no_probability=np_,yes_no_mass=yp+np_,
                            normalized_yes=yp/(yp+np_) if yp+np_>0 else None,input_tokens=int(inputs['input_ids'].shape[-1]),
                            output_tokens=int(generated.sequences.shape[-1]-inputs['input_ids'].shape[-1]),
                            answer=processor.tokenizer.decode(generated.sequences[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True),
                            preprocessing_seconds=preprocessing,inference_seconds=time.perf_counter()-inference_started,
                            peak_memory_bytes=torch.cuda.max_memory_allocated())
                    except Exception as error:
                        result.update(status='failure',error=repr(error));block['failures']+=1
                        fatal=any(text in repr(error).lower() for text in ('out of memory','device-side assert','illegal memory access'))
                    result['attempt_seconds']=time.perf_counter()-started
                    block['acquisition_seconds']+=result['attempt_seconds'];block['completed_calls']+=1
                    diagnostic_started=time.perf_counter()
                    if result['status']=='success':
                        name=f'{phase}-{row["sample_id"]}-{index:02d}.npz'
                        np.savez_compressed(args.output/name,first_token_logits=logits.cpu().numpy())
                        result['logits_file']=name
                    output.write(json.dumps(result)+'\n');output.flush()
                    block['diagnostic_seconds']+=time.perf_counter()-diagnostic_started
                    if fatal:
                        block['status']='fatal_partial_block';blocks.write(json.dumps(block)+'\n');blocks.flush()
                        raise RuntimeError('fatal GPU attempt retained; no resumption/expansion without inspection')
                block['status']='failure' if block['failures'] else 'success'
                blocks.write(json.dumps(block)+'\n');blocks.flush()
                print(json.dumps(block),flush=True)
        del model,processor
        for name in ('generated','inputs','logits','probabilities'):
            if name in locals():
                if name=='generated':del generated
                elif name=='inputs':del inputs
                elif name=='logits':del logits
                else:del probabilities
        gc.collect();torch.cuda.empty_cache()


if __name__=='__main__':main()
