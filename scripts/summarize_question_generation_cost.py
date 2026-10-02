"""Account new generation and scoring, excluding inherited claim history."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def generation_cost(artifact):
    attempts = artifact['generation_attempts']
    if len({a['prompt_group'] for a in attempts}) != len(attempts):
        raise ValueError('duplicate generation attempts')
    for attempt in attempts:
        if not math.isfinite(attempt['inference_seconds']) or attempt['inference_seconds'] < 0:
            raise ValueError('invalid generation time')
        for key in ('input_token_count', 'generated_token_count'):
            if type(attempt[key]) is not int or attempt[key] < 0:
                raise ValueError('invalid generation tokens')
    return dict(attempted_groups=len(attempts), new_validation_failures=sum(a['valid'] is False for a in attempts),
                inherited_failed_groups=artifact['inherited_failure_groups'],
                inference_seconds=sum(a['inference_seconds'] for a in attempts),
                input_tokens=sum(a['input_token_count'] for a in attempts),
                generated_tokens=sum(a['generated_token_count'] for a in attempts),
                load_seconds=artifact['load_seconds'], peak_allocated_bytes=artifact['inference_peak_memory_bytes'])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--questions', type=Path, required=True)
    parser.add_argument('--scoring', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    questions, scoring = [json.loads(p.read_text(encoding='utf-8')) for p in (args.questions, args.scoring)]
    if scoring['question_artifact_sha256'] != hashlib.sha256(args.questions.read_bytes()).hexdigest():
        raise ValueError('scoring question hash mismatch')
    generation = generation_cost(questions)
    calls = [q for r in scoring['results'] for q in r['questions']]
    visual = dict(images=len(scoring['results']), calls=len(calls),
                  inference_seconds=sum(q['inference_seconds'] for q in calls),
                  input_tokens=sum(q['input_token_count'] for q in calls), generated_tokens=None,
                  generated_token_status='not recorded; no estimate', runtime_failures=len(scoring['failures']),
                  load_seconds=scoring['load_seconds'], peak_allocated_bytes=scoring['inference_peak_memory_bytes'])
    receipt = dict(human_labels_read=False, generation=generation, visual=visual,
                   incremental_inference_seconds=generation['inference_seconds']+visual['inference_seconds'],
                   scope='new claim-to-question generation plus visual scoring; excludes inherited claim extraction, shared holistic and loading',
                   source_sha256={k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in
                                  (('questions', args.questions), ('scoring', args.scoring))})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
