"""Recompute aggregate slices from raw scores without builder functions."""
import csv
import hashlib
import json
import math
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def rows(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        return list(csv.DictReader(handle))


def main():
    paths = dict(raw=ROOT / 'data/raw/evalmuse/train_list.json',
                 manifest=ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
                 labels=ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv',
                 features=ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
                 protocol=ROOT / 'research/exploratory_error_slices_protocol_v1.md')
    receipt = json.loads((ROOT / 'research/artifacts/exploratory_error_slices_provenance.json').read_text(encoding='utf-8'))
    if receipt['sources_sha256'] != {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()}:
        raise ValueError('source hash mismatch')
    raw = json.loads(paths['raw'].read_text(encoding='utf-8'))
    raw_by_path = {r['img_path'].replace('\\', '/'): r for r in raw}
    manifest = rows(paths['manifest'])
    labels = {r['sample_id']: r for r in rows(paths['labels'])}
    features = {r['sample_id']: r for r in rows(paths['features'])}
    if len(raw_by_path) != len(raw) or len(manifest) != 2600 or {r['sample_id'] for r in manifest} != set(labels) or set(labels) != set(features):
        raise ValueError('source identity mismatch')
    derived = []
    for m in manifest:
        source, label, feature = raw_by_path[m['img_path']], labels[m['sample_id']], features[m['sample_id']]
        values = [(v-1)/4 for v in source['total_score']]
        y = sum(values)/len(values)
        if source['prompt'] != m['prompt'] or str(source['prompt_id']) != m['prompt_group'] or len(values) != int(label['human_rater_count']) or abs(y-float(label['human_score_01'])) > 1e-6:
            raise ValueError('reference join mismatch')
        std = math.sqrt(sum((v-y)**2 for v in values)/len(values))
        count = int(feature['atomic_question_count'])
        qbin = '0' if count == 0 else '1-3' if count < 4 else '4-6' if count < 7 else '7+'
        hbin = '0' if std == 0 else '(0,0.125]' if std <= .125 else '(0.125,0.25]' if std <= .25 else '>0.25'
        first, second, target = [float(feature[k]) for k in ('judge_1_score', 'judge_2_score', 'audited_score')]
        error = abs(target-float(label['human_score_01']))
        agree = abs(first-second) <= .1
        common = agree and abs(first-float(label['human_score_01'])) > .25 and abs(second-float(label['human_score_01'])) > .25 and (first-float(label['human_score_01']))*(second-float(label['human_score_01'])) > 0
        derived.append(dict(pool=m['experiment_pool'], prompt=m['prompt_group'], generator=m['generator'],
                            rater_count=str(len(values)), question_count_bin=qbin, human_spread_bin=hbin,
                            error=error, event=error > .25, agree=agree, common=common))
    aggregate = rows(ROOT / 'research/artifacts/exploratory_error_slices.csv')
    seen = set()
    for entry in aggregate:
        key = entry['pool'], entry['dimension'], entry['slice']
        if key in seen:
            raise ValueError('duplicate aggregate slice')
        seen.add(key)
        subset = [r for r in derived if (entry['pool'] == 'all' or r['pool'] == entry['pool'])
                  and (entry['dimension'] == 'overall' or r[entry['dimension']] == entry['slice'])]
        n, events, agreement, common = len(subset), sum(r['event'] for r in subset), sum(r['agree'] for r in subset), sum(r['common'] for r in subset)
        expected = dict(images=n, prompt_clusters=len({r['prompt'] for r in subset}), error_events=events,
                        agreement_images=agreement, common_error_events=common,
                        mean_absolute_error=sum(r['error'] for r in subset)/n if n else None,
                        error_rate=events/n if n else None, common_error_rate_all=common/n if n else None,
                        common_error_rate_agreement=common/agreement if agreement else None)
        for field, value in expected.items():
            if value is None:
                if entry[field] != '':
                    raise ValueError('zero denominator not null')
            elif not math.isfinite(float(entry[field])) or abs(float(entry[field])-value) > 1e-12:
                raise ValueError(f'aggregate mismatch: {key}/{field}')
    bins = dict(overall=['all'], question_count_bin=['0', '1-3', '4-6', '7+'],
                human_spread_bin=['0', '(0,0.125]', '(0.125,0.25]', '>0.25'],
                generator=sorted({r['generator'] for r in derived}), rater_count=sorted({r['rater_count'] for r in derived}))
    required = {(p, d, b) for p in ('all', 'test_seen_generators', 'test_heldout_generator') for d, values in bins.items() for b in values}
    if seen != required or len(aggregate) != receipt['aggregate_rows']:
        raise ValueError('slice coverage mismatch')
    print(json.dumps(dict(valid=True, images=2600, aggregate_slices=len(aggregate),
                          analysis_status='exploratory_post_reveal_descriptive')))


if __name__ == '__main__':
    main()
