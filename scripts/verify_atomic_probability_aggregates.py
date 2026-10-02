"""Recompute atomic aggregates from recorded Yes/No probabilities, label-free."""
import argparse
import json
import math
from pathlib import Path


def verify(scoring):
    ids, calls = set(), 0
    for row in scoring['results']:
        sid = row['sample_id']
        if not sid or sid in ids:
            raise ValueError('duplicate or empty sample ID')
        ids.add(sid)
        questions = row['questions']
        if len(questions) != row['atomic_question_count']:
            raise ValueError('question count mismatch')
        if not questions:
            if row['atomic_mean_raw'] is not None or row['atomic_min_raw'] is not None:
                raise ValueError('missing questions must not have an aggregate')
            continue
        values = []
        for question in questions:
            probs = [question[k] for k in ('normalized_yes_probability', 'normalized_no_probability',
                                           'yes_no_total_probability_mass', 'expected_answer_probability')]
            if any(type(v) not in (int, float) or not math.isfinite(v) or not 0 <= v <= 1 for v in probs):
                raise ValueError('invalid probability')
            if not math.isclose(probs[0] + probs[1], 1, abs_tol=1e-6):
                raise ValueError('Yes/No probabilities not normalized')
            if question['answer'] not in ('Yes', 'No'):
                raise ValueError('invalid expected answer')
            expected = probs[0 if question['answer'] == 'Yes' else 1]
            if not math.isclose(expected, probs[3], rel_tol=0, abs_tol=1e-12):
                raise ValueError('expected-answer probability mismatch')
            values.append(expected)
        for field, expected in (('atomic_mean_raw', sum(values)/len(values)), ('atomic_min_raw', min(values))):
            actual = row[field]
            if type(actual) not in (int, float) or not math.isfinite(actual) or not math.isclose(actual, expected, rel_tol=0, abs_tol=1e-12):
                raise ValueError('atomic aggregate mismatch')
        calls += len(questions)
    return dict(valid=True, images_verified=len(ids), calls_verified=calls, human_labels_read=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--artifact', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.artifact.read_text(encoding='utf-8')))))


if __name__ == '__main__':
    main()
