"""Independently reconstruct measured generation/scoring cost receipts."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--questions', type=Path, required=True)
    parser.add_argument('--scoring', type=Path, required=True)
    parser.add_argument('--receipt', type=Path, required=True)
    args = parser.parse_args()
    questions, scoring, receipt = [json.loads(p.read_text(encoding='utf-8')) for p in (args.questions, args.scoring, args.receipt)]
    hashes = {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in (('questions', args.questions), ('scoring', args.scoring))}
    if receipt['source_sha256'] != hashes or scoring['question_artifact_sha256'] != hashes['questions'] or receipt['human_labels_read'] is not False:
        raise ValueError('cost source mismatch')
    attempts = questions['generation_attempts']
    groups = [r['prompt_group'] for r in attempts]
    if len(set(groups)) != len(groups) or any(type(a['valid']) is not bool for a in attempts):
        raise ValueError('invalid generation attempts')
    generated = dict(attempted_groups=len(attempts), new_validation_failures=sum(not r['valid'] for r in attempts),
                     inherited_failed_groups=questions['inherited_failure_groups'],
                     inference_seconds=sum(r['inference_seconds'] for r in attempts),
                     input_tokens=sum(r['input_token_count'] for r in attempts),
                     generated_tokens=sum(r['generated_token_count'] for r in attempts),
                     load_seconds=questions['load_seconds'], peak_allocated_bytes=questions['inference_peak_memory_bytes'])
    calls = [q for image in scoring['results'] for q in image['questions']]
    visual = dict(images=len(scoring['results']), calls=len(calls),
                  inference_seconds=sum(c['inference_seconds'] for c in calls),
                  input_tokens=sum(c['input_token_count'] for c in calls), generated_tokens=None,
                  generated_token_status='not recorded; no estimate', runtime_failures=len(scoring['failures']),
                  load_seconds=scoring['load_seconds'], peak_allocated_bytes=scoring['inference_peak_memory_bytes'])
    for expected, observed in ((generated, receipt['generation']), (visual, receipt['visual'])):
        if set(expected) != set(observed):
            raise ValueError('cost field coverage mismatch')
        for key, value in expected.items():
            actual = observed[key]
            if isinstance(value, (int, float)):
                if not isinstance(actual, (int, float)) or not math.isfinite(actual) or abs(actual-value) > 1e-9:
                    raise ValueError(f'cost mismatch: {key}')
            elif actual != value:
                raise ValueError(f'cost status mismatch: {key}')
    total = generated['inference_seconds']+visual['inference_seconds']
    if abs(receipt['incremental_inference_seconds']-total) > 1e-9:
        raise ValueError('total incremental cost mismatch')
    print(json.dumps(dict(valid=True, generation_attempts=len(attempts), visual_calls=len(calls),
                          incremental_inference_seconds=total, human_labels_read=False)))


if __name__ == '__main__':
    main()
