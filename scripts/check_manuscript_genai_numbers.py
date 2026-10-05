"""Check named section-5.15 aggregate associations, not all manuscript claims."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(text, result, cost, diagnostic):
    section = ' '.join(text.split('### 5.15 ', 1)[1].split('### 5.16 ', 1)[0].split())
    primary = result['primary']
    names = ('D', 'L', 'E', 'combined_atomic', 'combined_extra')
    counts = [primary['endpoints'][name]['captured_error_events'] for name in names]
    mass = [100*primary['endpoints'][name]['captured_error_mass_fraction'] for name in names]
    expected = [
        f"There were {result['error_events']} reference-relative errors at the fixed .25 threshold.",
        f"At {primary['budget']} review slots, global raw disagreement found {counts[0]} errors, atomic discrepancy {counts[1]}, extra-judge discrepancy {counts[2]}, raw combined atomic {counts[3]}, and raw combined extra {counts[4]}.",
        'Their captured-error-mass percentages were respectively '+', '.join(f'{v:.2f}' for v in mass[:-1])+f', and {mass[-1]:.2f}.',
        f"Question generation succeeded structurally for {cost['successful_question_groups']} of {result['clusters']} prompts and failed for {cost['failed_question_groups']};",
        f"There were {cost['atomic_available_rows']} available atomic scores and {result['unavailable_images']} unavailable images;",
        f"{cost['fresh_atomic_increment_process_seconds']:,.3f} seconds versus {cost['extra_increment_process_seconds']:.3f} for the extra judge, a {cost['atomic_to_extra_increment_process_ratio']:.3f} ratio",
        f"The shared baseline costs {cost['shared_baseline_process_seconds']:.3f} seconds.",
    ]
    contrast = primary['contrasts']['L minus D']['metrics']
    for metric, label in [('error_recall','recall'), ('captured_error_mass_fraction','error-mass')]:
        values = contrast[metric]
        difference, low, high = [100*values[k] for k in ('difference_a_minus_b','ci95_low','ci95_high')]
        if label == 'recall':
            expected.append(f'recall was {difference:.2f} percentage points (95% paired prompt-cluster interval [{low:.2f}, {high:.2f}])')
        else:
            expected.append(f'error-mass difference was {difference:.2f} points ([{low:.2f}, {high:.2f}])')
    for rounding in ('matched_pilot_round','original_formal_ceil'):
        config = next(c for c in diagnostic['configurations'] if c['fraction']==.1 and c['rounding']==rounding)
        captured = [config['endpoints'][name]['captured_error_events'] for name in ('original_D','original_L','original_combined_rank')]
        if rounding == 'matched_pilot_round':
            expected.append(f"At the same {config['budget']} slots, original disagreement, discrepancy and combination found {captured[0]}, {captured[1]} and {captured[2]} errors.")
        else:
            assert captured == counts_original
            expected.append(f"The original ceiling rule instead gives {config['budget']} slots and the same error counts;")
        counts_original = captured
    missing = [claim for claim in expected if claim not in section]
    if missing: raise ValueError('section 5.15 aggregate association mismatch: '+repr(missing))
    assert result['reserve_labels_read'] is False and diagnostic['reserve_labels_read'] is False
    return len(expected)


def check_transport(text, diagnostic):
    section = ' '.join(text.split('### 5.15 ', 1)[1].split('### 5.16 ', 1)[0].split())
    point = diagnostic['scopes']['all']
    rho = diagnostic['spearman_point_estimates']
    fmt = lambda v: f'{v:.4f}'.replace('-0.', '-.').removeprefix('0')
    total = point['large_under_scores'] + point['large_over_scores']
    expected = [
        f"{point['large_under_scores']} of the {total} large reference-relative errors were under-scores and five were over-scores.",
        f"Mean Q was {fmt(point['Q_mean'])} versus {fmt(point['reference_mean'])} for the reference, giving signed bias {fmt(point['signed_bias'])}",
        f"({diagnostic['clusters']}-prompt bootstrap interval [{fmt(point['bias_ci95'][0])}, {fmt(point['bias_ci95'][1])}]) and MAE {fmt(point['mae'])}.",
        f"{fmt(rho['D'])} for disagreement, {fmt(rho['L'])} for the full fallback-treated atomic signal, and {fmt(rho['E'])} for the extra-judge signal;",
        f"gave {fmt(rho['L_available_only'])} for atomic discrepancy.",
        'All six generators had negative mean bias.',
    ]
    groups = [v for k, v in diagnostic['scopes'].items() if k != 'all']
    if (point['large_over_scores'] != 5 or len(groups) != 6
            or any(g['signed_bias'] >= 0 for g in groups)
            or diagnostic['calibration_refitted'] or diagnostic['reserve_labels_read']
            or diagnostic['causal_mechanism_identified']):
        raise ValueError('transport diagnostic count or interpretation boundary changed')
    if any(claim not in section for claim in expected):
        raise ValueError('transport diagnostic prose association mismatch')
    return len(expected)


def main():
    load = lambda name: json.loads((ROOT/'research/artifacts'/name).read_text(encoding='utf-8'))
    count = check((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),
                  load('genai_development_pilot_results_2026-10-05.json'),
                  load('genai_cost_pilot_measurements_2026-10-05.json'),
                  load('genai_selector_definition_diagnostic_2026-10-05.json'))
    transport_count = check_transport((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),
                                     load('genai_score_transport_diagnostic_2026-10-05.json'))
    print(f'OK: {count} pilot and {transport_count} transport associations in section 5.15; no private labels read')


if __name__ == '__main__': main()
