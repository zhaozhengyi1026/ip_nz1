"""Check bounded extraction completion; not a semantic correctness certificate."""
import argparse
import json
import math
from pathlib import Path

try:
    from scripts.atomic_claims import validate_claims, validate_questions, source_coverage
except ModuleNotFoundError:
    from atomic_claims import validate_claims, validate_questions, source_coverage


def validate(receipt, rows, generations, freeze):
    if receipt.get('human_labels_read') is not False or receipt.get('image_inputs_read') is not False:
        raise ValueError('development text-only scope required')
    if (receipt['model'],receipt['revision']) != (freeze['model'],freeze['revision']):
        raise ValueError('model identity mismatch')
    groups = receipt['prompt_groups']
    expected_count = freeze.get('development_group_count',8)
    if expected_count not in (8,16) or len(groups) != expected_count or len(set(groups)) != expected_count:
        raise ValueError('expected frozen bounded unique groups')
    expected = {(variant,group) for variant in freeze['variants'] for group in groups}
    observed = [(r['variant'],r['prompt_group']) for r in rows]
    if len(observed) != len(expected) or set(observed) != expected:
        raise ValueError('missing or duplicate attempts')
    for row in rows:
        if type(row['success']) is not bool:
            raise ValueError('success must be boolean')
        if not math.isfinite(row['attempt_seconds']) or row['attempt_seconds'] <= 0:
            raise ValueError('invalid attempt timing')
        if row['success']:
            result = row['result']
            claim_keys = ('id','source_text','claim','answer','type','visually_verifiable','invalid_reason')
            claims = validate_claims(row['prompt'],{'claims':[
                {key:c[key] for key in claim_keys} for c in result['claims']]})
            questions = validate_questions({'questions':[
                {key:q[key] for key in ('claim_id','question')} for q in result['questions']]},claims)
            if questions != result['questions']:
                raise ValueError('stored question metadata mismatch')
            if source_coverage(row['prompt'],claims) != result['source_coverage']:
                raise ValueError('source coverage mismatch')
        elif not row.get('error'):
            raise ValueError('failure explanation missing')
    logged = set()
    for generation in generations:
        key = (generation['variant'],generation['prompt_group'])
        if key not in expected: raise ValueError('unknown generation attempt')
        logged.add(key)
        for field in ('input_token_count','generated_token_count'):
            if type(generation[field]) is not int or generation[field] < 0:
                raise ValueError('invalid token count')
        if not math.isfinite(generation['inference_seconds']) or generation['inference_seconds'] <= 0:
            raise ValueError('invalid generation timing')
        if not isinstance(generation['raw_generation'],str):
            raise ValueError('raw generation missing')
    if any(r['success'] and (r['variant'],r['prompt_group']) not in logged for r in rows):
        raise ValueError('successful attempt without generation trace')
    return dict(completed_attempts=len(rows),successful_attempts=sum(r['success'] for r in rows),
                generation_count=len(generations),
                generation_seconds=sum(g['inference_seconds'] for g in generations),
                generated_tokens=sum(g['generated_token_count'] for g in generations),
                semantic_correctness_certified=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--freeze',type=Path,required=True)
    args = parser.parse_args()
    read = lambda name: json.loads((args.run/name).read_text(encoding='utf-8'))
    lines = lambda name: [json.loads(line) for line in (args.run/name).read_text(encoding='utf-8').splitlines()]
    print(json.dumps(validate(read('receipt.json'),lines('results.jsonl'),lines('generations.jsonl'),
                             json.loads(args.freeze.read_text(encoding='utf-8'))),indent=2))


if __name__ == '__main__': main()
