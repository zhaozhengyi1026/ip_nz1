"""Development-only full-extraction variants with preserved stage outputs."""
import argparse
import csv
import hashlib
import json
import time
from pathlib import Path


def select_development_groups(rows, count=8):
    if len(rows) != 400 or any(r['split'] != 'replacement_development' for r in rows):
        raise ValueError('expected fixed development pool')
    unique = {}
    for row in rows:
        group = row['prompt_group']
        if group in unique and unique[group] != row['prompt']:
            raise ValueError('prompt group conflict')
        unique[group] = row['prompt']
    selected = sorted(unique)[:count]
    if count <= 0 or len(selected) != count:
        raise ValueError('requested development groups unavailable')
    return {group: unique[group] for group in selected}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--freeze', type=Path, default=Path('research/artifacts/extraction_robustness_templates_2026-10-03.json'))
    args = parser.parse_args()
    import torch
    import transformers
    from transformers import AutoProcessor, Qwen3_5ForConditionalGeneration
    import generate_atomic_claim_questions as stage
    freeze_path = args.freeze
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    historical_source = Path('scripts/generate_atomic_claim_questions.py')
    if hashlib.sha256(historical_source.read_bytes()).hexdigest() != freeze['historical_source_sha256']:
        raise ValueError('historical extraction implementation mismatch')
    manifest = Path('research/artifacts/evalmuse_replacement_development_400_manifest.csv')
    with manifest.open(encoding='utf-8-sig',newline='') as handle:
        rows = list(csv.DictReader(handle))
    group_count = freeze.get('development_group_count',8)
    if group_count not in (8,16): raise ValueError('unsupported bounded development scope')
    unique = select_development_groups(rows,group_count)
    selected = list(unique)
    args.output.mkdir(parents=True,exist_ok=False)
    receipt = dict(model=freeze['model'],revision=freeze['revision'],prompt_groups=selected,
                   selection_rule=f'first {group_count} sorted replacement development prompt groups',
                   human_labels_read=False, image_inputs_read=False,
                   manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
                   template_freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                   source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    (args.output/'receipt.json').write_text(json.dumps(receipt,indent=2),encoding='utf-8')
    torch.manual_seed(6910)
    load_started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(freeze['model'],revision=freeze['revision'])
    model = Qwen3_5ForConditionalGeneration.from_pretrained(freeze['model'],revision=freeze['revision'],
                                                          dtype=torch.bfloat16,device_map='cuda:0').eval()
    torch.cuda.synchronize()
    (args.output/'load.json').write_text(json.dumps(dict(
        load_seconds=time.perf_counter()-load_started,
        torch_version=torch.__version__,
        transformers_version=transformers.__version__,
        gpu=torch.cuda.get_device_name(0),
        peak_memory_bytes=torch.cuda.max_memory_allocated()),indent=2),encoding='utf-8')
    generation_log = args.output/'generations.jsonl'
    active_attempt = {}

    def generate_json(model, processor, system_prompt, user_text, max_new_tokens):
        messages = [{'role':'system','content':[{'type':'text','text':system_prompt}]},
                    {'role':'user','content':[{'type':'text','text':user_text}]}]
        inputs = processor.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,
            enable_thinking=False,return_dict=True,return_tensors='pt').to(model.device)
        torch.cuda.synchronize()
        started = time.perf_counter()
        with torch.inference_mode():
            output = model.generate(**inputs,max_new_tokens=max_new_tokens,do_sample=False,use_cache=True)
        torch.cuda.synchronize()
        ids = output[0,inputs['input_ids'].shape[-1]:]
        raw = processor.tokenizer.decode(ids,skip_special_tokens=True)
        # Preserve every stage, including malformed JSON and failed repairs.
        with generation_log.open('a',encoding='utf-8') as generation_handle:
            generation_handle.write(json.dumps(dict(**active_attempt,system_prompt=system_prompt,
                user_text=user_text,raw_generation=raw,
                input_token_count=int(inputs['input_ids'].shape[-1]),
                generated_token_count=int(ids.shape[-1]),
                inference_seconds=time.perf_counter()-started))+'\n')
        return dict(value=stage.parse_json_object(raw),raw_generation=raw,
                    input_token_count=int(inputs['input_ids'].shape[-1]),
                    generated_token_count=int(ids.shape[-1]),inference_seconds=time.perf_counter()-started)

    # Only this process's module state changes; the historical file is unchanged.
    stage.generate_json = generate_json
    with (args.output/'results.jsonl').open('x',encoding='utf-8') as handle:
        for variant, templates in freeze['variants'].items():
            stage.CLAIM_SYSTEM_PROMPT = templates['claim_system_prompt']
            stage.CLAIM_REPAIR_SYSTEM_PROMPT = templates['claim_repair_system_prompt']
            stage.QUESTION_SYSTEM_PROMPT = templates['question_system_prompt']
            for group in selected:
                active_attempt.update(variant=variant,prompt_group=group)
                started = time.perf_counter()
                result = dict(variant=variant,prompt_group=group,prompt=unique[group])
                try:
                    result['result'] = stage.generate_one(model,processor,unique[group],1536,1536)
                    result['success'] = True
                except Exception as error:
                    result.update(success=False,error=repr(error))
                    if isinstance(error,stage.StageValidationError):
                        result.update(stage=error.stage,raw_generation=error.raw_generation,
                                      validation_cause=error.cause)
                result['attempt_seconds'] = time.perf_counter()-started
                handle.write(json.dumps(result)+'\n')
                handle.flush()
                print(json.dumps({k:result[k] for k in ('variant','prompt_group','success','attempt_seconds')}),flush=True)
                if not result['success'] and any(marker in result['error'].lower()
                    for marker in ('device-side assert','out of memory','illegal memory access')):
                    raise RuntimeError('fatal GPU failure; preserved completed attempts')


if __name__ == '__main__': main()
