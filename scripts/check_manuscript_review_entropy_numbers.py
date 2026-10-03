"""Check selected review/entropy prose against saved aggregates, not raw data."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(text, review, entropy):
    def section(start, end):
        return ' '.join(text.split(start, 1)[1].split(end, 1)[0].split())
    prose = section('### 5.6 ', '### 5.7 ')
    if review['reviewer_count'] != 1:
        raise ValueError('manuscript assumes one reviewer')
    r = review['per_reviewer'][0]
    n = r['rows']
    none = r['primary_category_counts']['no_clear_failure']
    visible = n - none
    snippets = [f'One reviewer completed all {n} frozen cases',
                f'{visible}/{n} cases ({100*visible/n:.1f}%)',
                f'{none}/{n} ({100*none/n:.1f}%)',
                f"{r['severity_counts']['catastrophic']} were catastrophic, {r['severity_counts']['material']} material, and {r['severity_counts']['minor']} minor",
                f"{r['pixel_verifiable_counts']['yes']}/{visible}"]
    for key, name in [('global_scene', 'global-scene failure'),
                      ('fine_grained_entity', 'fine-grained entity failure'),
                      ('text_or_symbol', 'text or symbol failure'),
                      ('action_or_interaction', 'action or interaction failure')]:
        snippets.append(f"{name} ({r['primary_category_counts'][key]})")
    for key, label in [('common_error_missed_by_disagreement', 'common errors missed by disagreement'),
                       ('disagreement_true_positive', 'disagreement true positives'),
                       ('discrepancy_unique_true_positive', 'discrepancy-unique true positives'),
                       ('discrepancy_false_positive', 'nominal discrepancy false positives')]:
        counts = r['category_by_stratum'][key]
        total = sum(counts.values())
        snippets.append(f"{total-counts.get('no_clear_failure', 0)}/{total} {label}")
    q = r['reference_score_questionable_counts']
    snippets.extend([f"{q['yes']}/{n} benchmark reference scores unreasonable and {q['uncertain']}/{n} uncertain"])
    q = r['reference_score_questionable_by_stratum']['discrepancy_false_positive']
    total = sum(q.values())
    snippets.append(f"{q['yes']}/{total} reference scores were judged unreasonable and {q['uncertain']}/{total} uncertain")
    for s in snippets:
        if s not in prose:
            raise ValueError('review manuscript mismatch: '+s)
    prose = section('### 5.10 ', '### 5.11 ')
    e = next(r for r in entropy['reports'] if r['fraction'] == entropy['primary_budget'])
    extra = [f"primary{100*e['fraction']:.0f}% budget captures{e['captured_events']} of{e['events']} development large errors ({100*e['error_recall']:.2f}% recall)",
             f"expected recall{100*e['expected_uniform_random_recall']:.0f}%",
             f"[{100*e['difference_ci95_low']:.2f},{100*e['difference_ci95_high']:.2f}]"]
    if entropy['gate_passed'] or entropy['test_labels_read']:
        raise ValueError('entropy decision or label-use boundary changed')
    for s in extra:
        if s not in prose:
            raise ValueError('entropy manuscript mismatch: '+s)
    return len(snippets) + len(extra)


def main():
    a = ROOT/'research/artifacts'
    count = check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),
                  json.loads((a/'evalmuse_test_2600_failure_review_summary.json').read_text(encoding='utf-8')),
                  json.loads((a/'exploratory_response_entropy_development_gate.json').read_text(encoding='utf-8')))
    print(json.dumps(dict(valid=True, checked_snippets=count,
                         scope='selected section5.6 review counts and5.10 entropy gate',
                         all_manuscript_numbers_verified=False, raw_data_recomputed=False)))


if __name__ == '__main__':
    main()
