"""Compare fresh development questions with frozen cached inputs, without labels."""
import argparse
import hashlib
import json
import math
from collections import Counter
from pathlib import Path
import numpy as np


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compare(cohort, groups):
    old = {r['prompt_group']: r for r in cohort['samples']}
    fresh = {r['prompt_group']: r for r in groups}
    if len(old) != 64 or len(fresh) != len(groups) or set(old) != set(fresh):
        raise ValueError('incomplete or duplicate fixed cohort')
    counts = Counter()
    rows = []
    for identity, sample in old.items():
        row = fresh[identity]
        if row['prompt'] != sample['prompt']:
            raise ValueError('prompt drift')
        if row['status'] not in ('success', 'failure'):
            raise ValueError('unknown status')
        seconds = row['generation_attempt_seconds']
        if not isinstance(seconds, (float, int)) or not math.isfinite(seconds) or seconds < 0:
            raise ValueError('invalid attempt time')
        cached = sample['questions']
        new = row['result']['questions'] if row['status'] == 'success' else None
        state = 'fresh_failed' if new is None else (
            'exact_questions' if new == cached else 'changed_questions')
        counts[state] += 1
        counts['cached_questions'] += len(cached)
        counts['fresh_success_questions'] += len(new) if new is not None else 0
        rows.append(dict(prompt_group=identity, state=state,
                         cached_questions=cached, fresh_questions=new,
                         error=row.get('error'), seconds=seconds))
    def timing(subset):
        values = [r['seconds'] for r in subset]
        return dict(groups=len(values), total_seconds=math.fsum(values),
                    quantiles_seconds=dict(zip(('min','p25','median','p75','p90','max'),
                        np.quantile(values, [0,.25,.5,.75,.9,1]).tolist())) if values else {})
    return dict(counts=dict(counts), all_attempts=timing(rows),
                successful_attempts=timing([r for r in rows if r['state'] != 'fresh_failed']),
                failed_attempts=timing([r for r in rows if r['state'] == 'fresh_failed']),
                failure_reasons=dict(Counter(r['error'] for r in rows if r['state'] == 'fresh_failed'))), rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--details', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists() or args.details.exists():
        raise FileExistsError('refusing to overwrite comparison')
    cohort = Path('research/artifacts/resource_control_development_cohort_2026-10-04.json')
    groups = args.run / 'groups.jsonl'
    if sha(cohort) != '9cdab71778e39f4b916b74f239528ba3dd0d6d258c979dce3cce7f874b728263':
        raise ValueError('frozen cohort changed')
    report, rows = compare(json.loads(cohort.read_text(encoding='utf-8')),
                          [json.loads(line) for line in groups.read_text(encoding='utf-8').splitlines()])
    report.update(status='development_question_drift_diagnostic', human_labels_read=False,
                  semantic_equivalence_certified=False, old_scores_reusable_for_changed_questions=False,
                  input_sha256={cohort.name: sha(cohort), groups.name: sha(groups)},
                  source_sha256=sha(Path(__file__)))
    with args.details.open('x', encoding='utf-8') as handle:
        json.dump(rows, handle, indent=2)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
