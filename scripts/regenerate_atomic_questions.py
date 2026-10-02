"""Reword questions from frozen claims, never from images or human labels."""
import argparse
import hashlib
import json
import time
from pathlib import Path
try:
    from .atomic_claims import validate_questions
except ImportError:
    from atomic_claims import validate_questions

QUESTION_PROMPT = '''Write one standalone Yes/No visual question for each supplied claim, in order.
Ask directly about its stated object, property, number, action, relationship,
text or style. Retain all conditions and named entities from that one claim;
add no condition from another claim. The intended answer must equal the supplied
answer. For a No answer, ask about the positive proposition, not its negation.
Use clear explicit nouns rather than pronouns. Return only a JSON object with
key questions: an array of objects with exactly claim_id and question. Preserve
every claim_id and generate exactly one question per claim. No markdown.'''


def claim_input(record):
    claims = record['claims']
    if len({c['id'] for c in claims}) != len(claims):
        raise ValueError('duplicate claim IDs')
    return json.dumps([{k: c[k] for k in ('id', 'source_text', 'claim', 'answer', 'type')}
                       for c in claims if c['visually_verifiable']], ensure_ascii=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--max-new-tokens', type=int, default=1536)
    args = parser.parse_args()
    if args.output.exists() or args.max_new_tokens < 1:
        raise ValueError('output exists or invalid token budget')
    source = json.loads(args.source.read_text(encoding='utf-8'))
    groups = [r['prompt_group'] for r in source['records'] + source['failures']]
    if source['schema_version'] != 9 or len(groups) != len(set(groups)):
        raise ValueError('invalid source question artifact')
    for record in source['records']:
        claim_input(record)
    import torch
    from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
    from generate_atomic_questions import parse_json_object
    model_id = 'Qwen/Qwen3-VL-8B-Instruct'
    revision = '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'
    if not torch.cuda.is_available():
        raise RuntimeError('CUDA required')
    torch.manual_seed(0)
    torch.cuda.manual_seed_all(0)
    started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(model_id, revision=revision)
    model = Qwen3VLForConditionalGeneration.from_pretrained(model_id, revision=revision,
                 dtype=torch.bfloat16, device_map='cuda:0').eval()
    torch.cuda.synchronize()
    load_seconds = time.perf_counter()-started
    torch.cuda.reset_peak_memory_stats()
    records, failures, attempts = [], list(source['failures']), []
    for index, record in enumerate(source['records']):
        messages = [{'role': 'system', 'content': [{'type': 'text', 'text': QUESTION_PROMPT}]},
                    {'role': 'user', 'content': [{'type': 'text', 'text': 'Claims:\n'+claim_input(record)}]}]
        inputs = processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                     return_dict=True, return_tensors='pt').to(model.device)
        torch.cuda.synchronize()
        started = time.perf_counter()
        with torch.inference_mode():
            generated = model.generate(**inputs, max_new_tokens=args.max_new_tokens,
                                       do_sample=False, use_cache=True)
        torch.cuda.synchronize()
        elapsed = time.perf_counter()-started
        token_ids = generated[0, inputs['input_ids'].shape[-1]:]
        raw = processor.tokenizer.decode(token_ids, skip_special_tokens=True)
        attempt = dict(prompt_group=record['prompt_group'], raw_generation=raw,
                       input_token_count=int(inputs['input_ids'].shape[-1]),
                       generated_token_count=int(token_ids.shape[-1]), inference_seconds=elapsed)
        try:
            questions = validate_questions(parse_json_object(raw), record['claims'])
            updated = dict(record)
            updated['questions'] = questions
            updated['question_generation'] = dict(attempt)
            # Inherited claim-generation history remains original, not new work.
            records.append(updated)
            attempt['valid'] = True
        except Exception as error:
            attempt.update(valid=False, error=repr(error))
            failures.append(dict(prompt_group=record['prompt_group'], prompt=record['prompt'],
                                 stage='question_regeneration', error=repr(error), raw_generation=raw))
        attempts.append(attempt)
        print(f'{index+1}/{len(source["records"])} valid={attempt["valid"]}', flush=True)
    artifact = dict(schema_version=9, pipeline='frozen_claims_to_reworded_questions',
                    model_id=model_id, revision=revision, question_system_prompt=QUESTION_PROMPT,
                    question_system_prompt_sha256=hashlib.sha256(QUESTION_PROMPT.encode()).hexdigest(),
                    source_questions_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
                    implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                    human_labels_read=False, inherited_failure_groups=len(source['failures']),
                    inherited_claim_history='original generation; excluded from new runtime',
                    load_seconds=load_seconds, inference_peak_memory_bytes=torch.cuda.max_memory_allocated(),
                    generation_attempts=attempts, records=records, failures=failures)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(artifact, handle, indent=2, ensure_ascii=False)
    print(f'wrote {args.output}', flush=True)


if __name__ == '__main__':
    main()
