"""Aggregate hypothetical completions; never write imputed human labels."""
import argparse
import csv
import hashlib
import itertools
import json
from pathlib import Path


def enumerate_bounds(images):
    """Each image has known mismatch counts and paired unknown predictions."""
    if not images or any(r['conditions'] <= 0 for r in images):
        raise ValueError('nonempty positive-denominator images required')
    unknown = [(i, p) for i, r in enumerate(images) for p in r['unknown_predictions']]
    if len(unknown) > 16:
        raise ValueError('exhaustive enumeration limited to sixteen unknowns')
    values = []
    for completion in itertools.product((False, True), repeat=len(unknown)):
        counts = [list(r['known_mismatches']) for r in images]
        for answer, (i, predictions) in zip(completion, unknown):
            for j in range(2):
                counts[i][j] += predictions[j] != answer
        means = [sum(c[j] / r['conditions'] for c, r in zip(counts, images)) / len(images)
                 for j in range(2)]
        values.append((*means, means[0] - means[1]))
    return dict(unknown_answers=len(unknown), scenarios=len(values),
                qwen_range=[min(v[0] for v in values), max(v[0] for v in values)],
                gemma_range=[min(v[1] for v in values), max(v[1] for v in values)],
                difference_range=[min(v[2] for v in values), max(v[2] for v in values)],
                unknown_predictions_same=sum(p[0] == p[1] for _, p in unknown),
                unknown_predictions_both_yes=sum(all(p) for _, p in unknown))


def main():
    parser = argparse.ArgumentParser()
    for key in ('summary', 'annotations', 'mapping', 'qwen_run', 'gemma_run', 'output'):
        parser.add_argument('--' + key.replace('_', '-'), type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('output overwrite refused')
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    read = lambda p: list(csv.DictReader(p.open(encoding='utf-8-sig', newline='')))
    summary = json.loads(args.summary.read_text(encoding='utf-8'))
    for key in ('annotations', 'mapping'):
        if sha(getattr(args, key)) != summary['input_sha256'][key]:
            raise ValueError('input does not match validated human summary')
    names = ('Qwen/Qwen3.8-27B', 'google/gemma-4-26B-A4B-it')
    if not summary['complete_export'] or len(summary['images']) != 48:
        raise ValueError('complete fixed panel required')
    machine = []
    for name, run in zip(names, (args.qwen_run, args.gemma_run)):
        for filename, key in (('scores.jsonl', 'scores'), ('receipt.json', 'receipt')):
            if sha(run / filename) != summary['judges'][name]['source_sha256'][key]:
                raise ValueError('judge inputs changed since validated summary')
        scores = [json.loads(line) for line in (run / 'scores.jsonl').read_text(encoding='utf-8').splitlines()]
        machine.append({(r['channel'], int(r['seed']), r['criterion_id']): r for r in scores})
    mapping = {r['image_id']: r for r in read(args.mapping)}
    grouped = {}
    for row in read(args.annotations):
        grouped.setdefault(row['image_id'], []).append(row)
    images = []
    for image in summary['images']:
        ident = mapping[image['image_id']]
        rows = grouped[image['image_id']]
        mismatches = [0, 0]
        unknown = []
        for row in rows:
            key = (ident['channel'], int(ident['seed']), row['criterion_id'])
            probabilities = [scores[key]['normalized_yes'] for scores in machine]
            if any(p is None for p in probabilities):
                raise ValueError('undefined prediction cannot be silently imputed')
            predictions = tuple(p >= .5 for p in probabilities)
            if row['answer'] == 'uncertain':
                unknown.append(predictions)
            elif row['answer'] in ('yes', 'no'):
                for j in range(2):
                    mismatches[j] += predictions[j] != (row['answer'] == 'yes')
            else:
                raise ValueError('missing or invalid human answer')
        images.append(dict(conditions=len(rows), known_mismatches=mismatches,
                           unknown_predictions=unknown))
    result = enumerate_bounds(images)
    result.update(status='hypothetical_completions_not_new_labels',
                  denominator='all_fixed_conditions_per_image_then_image_equal_weight',
                  bounds_are_confidence_intervals=False, population_ranking_claimed=False,
                  input_summary_sha256=sha(args.summary), source_sha256=sha(Path(__file__)))
    with args.output.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
