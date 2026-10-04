"""Fixed checklist scoring on both fresh generators, without human labels."""
import argparse
import hashlib
import json
import time
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--model-family',choices=('qwen38','gemma4'),required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    rubric_path = Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json')
    rubric_sha = hashlib.sha256(rubric_path.read_bytes()).hexdigest()
    if rubric_sha!='b199b6b9681b9e46f9961ee710be29570cab8dbd09808353d97032bbabd6d3db':
        raise ValueError('rubric mismatch')
    rubric = json.loads(rubric_path.read_text(encoding='utf-8'))
    from check_fresh_t2i_panel import validate
    panel_path = Path('research/artifacts/fresh_t2i_prompt_panel_2026-10-04.json')
    panel_sha = hashlib.sha256(panel_path.read_bytes()).hexdigest()
    if rubric['panel_sha256'] != panel_sha:
        raise ValueError('rubric panel provenance mismatch')
    panel = json.loads(panel_path.read_text(encoding='utf-8'))
    items = []
    input_hashes = {}
    for channel,run in (('flux2',Path('artifacts/flux2-fresh-panel-642326')),
                        ('ming',Path('artifacts/ming-fresh-panel-642357'))):
        score_path = run/'results.jsonl'
        rows = [json.loads(line) for line in score_path.read_text().splitlines()]
        generator_receipt = json.loads((run/'receipt.json').read_text(encoding='utf-8'))
        if generator_receipt['panel_sha256'] != panel_sha:
            raise ValueError('generator panel provenance mismatch')
        validate(panel,generator_receipt,rows,run,channel)
        by_key = {(r['prompt_id'],r['seed']):r for r in rows}
        if len(rows)!=24 or len(by_key)!=24: raise ValueError('generator grid mismatch')
        input_hashes[channel] = hashlib.sha256(score_path.read_bytes()).hexdigest()
        for prompt in rubric['prompts']:
            for seed in (6910,6911):
                row = by_key[(prompt['prompt_id'],seed)]
                name = f"{prompt['prompt_id']}-{seed}.png"
                path = run/name
                if not row['success'] or row['image_file']!=name or row['prompt']!=prompt['prompt']:
                    raise ValueError('invalid generation identity')
                if hashlib.sha256(path.read_bytes()).hexdigest()!=row['image_sha256']:
                    raise ValueError('image provenance mismatch')
                for criterion in prompt['criteria']:
                    text = 'Does the image satisfy this requirement? Answer only Yes or No.\nOriginal prompt: '+prompt['prompt']+'\nRequirement: '+criterion['text_zh']
                    items.append(dict(channel=channel,prompt_id=prompt['prompt_id'],seed=seed,
                        criterion_id=criterion['criterion_id'],path=path,text=text))
    if len(items)!=336: raise ValueError('fixed item count mismatch')
    import torch, transformers
    from PIL import Image
    from transformers import AutoProcessor, Gemma4ForConditionalGeneration, Qwen3_5ForConditionalGeneration
    qwen = args.model_family=='qwen38'
    model_id = 'Qwen/Qwen3.8-27B' if qwen else 'google/gemma-4-26B-A4B-it'
    revision = '1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0' if qwen else '4d7ae4984b7db7de8f8457170b3f1a419ee76d52'
    args.output.mkdir(parents=True,exist_ok=False)
    receipt = dict(model=model_id,revision=revision,human_labels_read=False,rubric_sha256=rubric_sha,
        generator_scores_sha256=input_hashes,expected_observations=336,
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        torch=torch.__version__,transformers=transformers.__version__)
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2))
    started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(model_id,revision=revision)
    cls = Qwen3_5ForConditionalGeneration if qwen else Gemma4ForConditionalGeneration
    model = cls.from_pretrained(model_id,revision=revision,dtype=torch.bfloat16,device_map='cuda:0',
        **({} if qwen else {'experts_implementation':'eager'})).eval()
    torch.cuda.synchronize()
    variants = {s:processor.tokenizer.encode(s,add_special_tokens=False) for s in ('Yes',' yes','YES','No',' no','NO')}
    yes = sorted({ids[0] for s,ids in variants.items() if s.lower().strip()=='yes' and len(ids)==1})
    no = sorted({ids[0] for s,ids in variants.items() if s.lower().strip()=='no' and len(ids)==1})
    if not yes or not no or set(yes)&set(no): raise ValueError('binary token sets invalid')
    (args.output/'load.json').write_text(json.dumps(dict(load_seconds=time.perf_counter()-started,
        token_variants=variants,yes_ids=yes,no_ids=no,gpu=torch.cuda.get_device_name(0)),indent=2))
    with (args.output/'scores.jsonl').open('x') as handle:
        for item in items:
            with Image.open(item['path']) as opened:
                messages = [{'role':'user','content':[{'type':'image','image':opened.convert('RGB')},
                    {'type':'text','text':item['text']}]}]
                inputs = processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,
                    enable_thinking=False,return_dict=True,return_tensors='pt').to(model.device)
            torch.cuda.reset_peak_memory_stats();torch.cuda.synchronize()
            started = time.perf_counter()
            with torch.inference_mode():
                generated = model.generate(**inputs,max_new_tokens=8,do_sample=False,
                    return_dict_in_generate=True,output_scores=True)
            torch.cuda.synchronize()
            probability = torch.softmax(generated.scores[0][0].float(),dim=-1)
            yp,np = probability[yes].sum().item(),probability[no].sum().item()
            row = {k:item[k] for k in ('channel','prompt_id','seed','criterion_id')}
            row.update(yes_probability=yp,no_probability=np,yes_no_mass=yp+np,
                normalized_yes=yp/(yp+np) if yp+np>0 else None,
                answer=processor.tokenizer.decode(generated.sequences[0,inputs['input_ids'].shape[-1]:],skip_special_tokens=True),
                input_tokens=int(inputs['input_ids'].shape[-1]),output_tokens=int(generated.sequences.shape[-1]-inputs['input_ids'].shape[-1]),
                inference_seconds=time.perf_counter()-started,peak_memory_bytes=torch.cuda.max_memory_allocated())
            handle.write(json.dumps(row)+'\n');handle.flush()
            print(json.dumps(row),flush=True)


if __name__ == '__main__': main()
