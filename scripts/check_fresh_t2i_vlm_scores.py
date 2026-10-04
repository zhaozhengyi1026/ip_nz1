"""CPU-only fixed-grid and probability checks; no human labels or quality claim."""
import argparse
import hashlib
import json
import math
from pathlib import Path


def validate(rubric, rows):
    expected = {(channel, p['prompt_id'], seed, c['criterion_id'])
                for channel in ('flux2', 'ming') for p in rubric['prompts']
                for seed in (6910, 6911) for c in p['criteria']}
    observed = [(r['channel'], r['prompt_id'], r['seed'], r['criterion_id']) for r in rows]
    if len(observed) != len(expected) or set(observed) != expected:
        raise ValueError('missing, unexpected or duplicate score identities')
    low_mass = malformed = 0
    for row in rows:
        yes, no, mass = (row[k] for k in ('yes_probability', 'no_probability', 'yes_no_mass'))
        if not all(type(v) in (int, float) and math.isfinite(v) and 0 <= v <= 1.000001
                   for v in (yes, no, mass)):
            raise ValueError('invalid probabilities')
        if not math.isclose(yes + no, mass, abs_tol=1e-9, rel_tol=1e-7):
            raise ValueError('binary mass mismatch')
        normalized = row['normalized_yes']
        if mass == 0:
            if normalized is not None: raise ValueError('zero mass must remain undefined')
        elif not isinstance(normalized, (int, float)) or not math.isclose(
                normalized, yes / mass, abs_tol=1e-9, rel_tol=1e-7):
            raise ValueError('normalization mismatch')
        if not math.isfinite(row['inference_seconds']) or row['inference_seconds'] <= 0:
            raise ValueError('invalid timing')
        if type(row['input_tokens']) is not int or row['input_tokens'] <= 0:
            raise ValueError('invalid input tokens')
        if type(row['output_tokens']) is not int or not 1 <= row['output_tokens'] <= 8:
            raise ValueError('invalid output tokens')
        low_mass += mass < .9
        malformed += row['answer'].strip().lower().rstrip('.!') not in ('yes', 'no')
    return dict(observations=len(rows), low_binary_mass_below_09=low_mass,
                non_binary_answers=malformed, human_labels_read=False,
                semantic_accuracy_certified=False, unfavorable_rows_retained=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    args = parser.parse_args()
    rubric_path = Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json')
    receipt = json.loads((args.run / 'receipt.json').read_text(encoding='utf-8'))
    revisions = {'Qwen/Qwen3.8-27B': '1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0',
                 'google/gemma-4-26B-A4B-it': '4d7ae4984b7db7de8f8457170b3f1a419ee76d52'}
    if receipt.get('model') not in revisions or receipt.get('revision') != revisions[receipt['model']]:
        raise ValueError('fixed judge identity mismatch')
    if receipt.get('expected_observations') != 336:
        raise ValueError('expected fixed scope mismatch')
    if receipt['human_labels_read'] is not False or receipt['rubric_sha256'] != hashlib.sha256(rubric_path.read_bytes()).hexdigest():
        raise ValueError('rubric or label boundary mismatch')
    rows = [json.loads(line) for line in (args.run / 'scores.jsonl').read_text(encoding='utf-8').splitlines()]
    print(json.dumps(validate(json.loads(rubric_path.read_text(encoding='utf-8')), rows), indent=2))


if __name__ == '__main__': main()
