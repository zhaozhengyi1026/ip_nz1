"""Verify regenerated question coverage, unchanged claims and runtime records."""
import argparse
import hashlib
import json
import math
from pathlib import Path
try:
    from .atomic_claims import validate_questions
    from .regenerate_atomic_questions import QUESTION_PROMPT
except ImportError:
    from atomic_claims import validate_questions
    from regenerate_atomic_questions import QUESTION_PROMPT


def validate(source, output, source_sha):
    if output.get('source_questions_sha256') != source_sha or output.get('human_labels_read') is not False:
        raise ValueError('source provenance mismatch')
    if output.get('question_system_prompt') != QUESTION_PROMPT or output.get('question_system_prompt_sha256') != hashlib.sha256(QUESTION_PROMPT.encode()).hexdigest():
        raise ValueError('generation prompt mismatch')
    if output.get('schema_version') != 9:
        raise ValueError('schema mismatch')
    old = {r['prompt_group']: r for r in source['records']}
    old_failed = {r['prompt_group']: r for r in source['failures']}
    if len(old)+len(old_failed) != len(source['records'])+len(source['failures']) or set(old)&set(old_failed):
        raise ValueError('duplicate source groups')
    successful = {r['prompt_group']: r for r in output['records']}
    failed = {r['prompt_group']: r for r in output['failures']}
    if len(successful)+len(failed) != len(output['records'])+len(output['failures']) or set(successful)&set(failed):
        raise ValueError('duplicate output groups')
    if set(successful)|set(failed) != set(old)|set(old_failed) or not set(old_failed) <= set(failed):
        raise ValueError('group coverage mismatch')
    for group, record in old_failed.items():
        if failed[group] != record:
            raise ValueError('inherited failure changed')
    attempts = {r['prompt_group']: r for r in output['generation_attempts']}
    if len(attempts) != len(output['generation_attempts']) or set(attempts) != set(old):
        raise ValueError('generation attempt coverage mismatch')
    count, identical = 0, 0
    for group, attempt in attempts.items():
        if attempt['valid'] is not (group in successful):
            raise ValueError('attempt status mismatch')
        if not math.isfinite(attempt['inference_seconds']) or attempt['inference_seconds'] < 0:
            raise ValueError('invalid runtime')
        for key in ('input_token_count', 'generated_token_count'):
            if type(attempt[key]) is not int or attempt[key] < 0:
                raise ValueError('invalid token count')
    for group, record in successful.items():
        prior = old[group]
        if {k: v for k, v in record.items() if k not in ('questions', 'question_generation')} != {k: v for k, v in prior.items() if k not in ('questions', 'question_generation')}:
            raise ValueError('frozen claim history changed')
        normalized = validate_questions({'questions': [{k: q[k] for k in ('claim_id', 'question')}
                                                        for q in record['questions']]}, prior['claims'])
        if normalized != record['questions'] or record['question_generation'] != {k: v for k, v in attempts[group].items() if k != 'valid'}:
            raise ValueError('question mapping or generation history mismatch')
        for new, original in zip(record['questions'], prior['questions']):
            count += 1
            identical += new['question'] == original['question']
    return dict(valid=True, successful_groups=len(successful), inherited_failed_groups=len(old_failed),
                new_failed_groups=len(failed)-len(old_failed), questions=count,
                identical_question_texts=identical, human_labels_read=False,
                semantic_equivalence='requires separate source/question review; structural validation is not proof')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--artifact', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(validate(json.loads(args.source.read_text(encoding='utf-8')),
                             json.loads(args.artifact.read_text(encoding='utf-8')),
                             hashlib.sha256(args.source.read_bytes()).hexdigest())))


if __name__ == '__main__':
    main()
