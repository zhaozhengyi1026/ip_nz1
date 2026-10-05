"""Post-result development reference robustness; primary labels remain unchanged."""
import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


def diagnose(signals, labels):
    references = {r['sample_id']: r for r in labels}
    if len(references) != len(labels) or len({r['sample_id'] for r in signals}) != len(signals):
        raise ValueError('duplicate sample IDs')
    counts = Counter()
    strata = {}
    for row in signals:
        ref = references[row['sample_id']]
        if int(ref['rater_count']) != 3:
            raise ValueError('three-rater references required')
        low, high = [(float(ref[k])-1)/4 for k in ('rater_min', 'rater_max')]
        mean, q = float(ref['human_score_01']), float(row['Q'])
        if not (0 <= low <= mean <= high <= 1 and 0 <= q <= 1):
            raise ValueError('invalid normalized reference range')
        error = abs(q-mean) > .25
        under, over = low-q > .25, q-high > .25
        robust = under or over
        if robust and not error:
            raise ValueError('reference robustness must be a subset of primary errors')
        for key, value in dict(images=1, primary_mean_errors=error,
                               all_raters_same_direction_large=robust,
                               mean_error_not_all_raters_large=error and not robust,
                               robust_under_scores=under, robust_over_scores=over).items():
            counts[key] += value
        span = str(float(ref['rater_max'])-float(ref['rater_min']))
        group = strata.setdefault(span, dict(images=0, primary_mean_errors=0,
                                             all_raters_same_direction_large=0))
        group['images'] += 1
        group['primary_mean_errors'] += error
        group['all_raters_same_direction_large'] += robust
    return dict(counts), dict(sorted(strata.items(), key=lambda item: float(item[0])))


def frozen_selection_counts(signals, labels, selections):
    references = {r['sample_id']: r for r in labels}
    features = {r['sample_id']: r for r in signals}
    robust = {key for key, row in features.items()
              if (float(references[key]['rater_min'])-1)/4-float(row['Q']) > .25
              or float(row['Q'])-(float(references[key]['rater_max'])-1)/4 > .25}
    output = {}
    methods = {'D', 'L', 'E', 'combined_atomic', 'combined_extra'}
    if set(selections) != {'0.05', '0.1', '0.2'}:
        raise ValueError('fixed budget grid required')
    for fraction, chosen in selections.items():
        budget = int(len(signals)*float(fraction)+.5)
        if set(chosen) != methods:
            raise ValueError('fixed methods required')
        cells = {}
        for method, ids in chosen.items():
            expected = sorted(features, key=lambda k: (-float(features[k][method]), k))[:budget]
            if ids != expected:
                raise ValueError('frozen selection is not the original fixed ranking')
            count = len(set(ids) & robust)
            cells[method] = dict(captured_strict_reference_events=count,
                                 strict_event_recall=count/len(robust) if robust else None)
        output[fraction] = dict(original_full_pool_budget=budget, strict_events=len(robust), methods=cells)
    return output


def main():
    parser = argparse.ArgumentParser()
    for key in ('signals', 'labels', 'output'):
        parser.add_argument('--'+key, type=Path, required=True)
    parser.add_argument('--selections', type=Path)
    args = parser.parse_args()
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    expected = dict(signals='e9da0bcfdd64eb821e375ff72cbabd5d938a7f883d45cbf8df3002218e1cbc2e',
                    labels='0ba7d32f4877f91f86d546a063421a5abd70c5db7202bbdba4a9bb231aace701')
    if any(sha(getattr(args,k)) != v for k,v in expected.items()):
        raise ValueError('fixed development input SHA mismatch')
    read = lambda p: list(csv.DictReader(p.open(encoding='utf-8-sig', newline='')))
    signals, labels = read(args.signals), read(args.labels)
    counts, strata = diagnose(signals, labels)
    if counts['images'] != 384:
        raise ValueError('fixed pilot image count required')
    result = dict(status='post_result_development_reference_spread_diagnostic',
                  counts=counts, raw_1_to_5_rater_span_strata=strata,
                  robust_definition='all three references more than .25 from Q in the same direction',
                  primary_mean_reference_unchanged=True, reserve_labels_read=False,
                  rater_scores_are_objective_truth=False, selection_recomputed=False,
                  input_sha256=expected, source_sha256=sha(Path(__file__)))
    if args.selections is not None:
        digest = sha(args.selections)
        if digest != '89c3213f8cdd4bf3d5b1d039cd25b96c6a6d6565c114ee068b02a7d57e2c6258':
            raise ValueError('fixed selection SHA mismatch')
        result['input_sha256']['selections'] = digest
        result['frozen_selection_sensitivity'] = frozen_selection_counts(
            signals, labels, json.loads(args.selections.read_text(encoding='utf-8')))
        result['sensitivity_is_primary_endpoint'] = False
        result['sensitivity_intervals_computed'] = False
    with args.output.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps(result))


if __name__ == '__main__':
    main()
