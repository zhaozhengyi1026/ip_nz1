"""Summarize fixed post-reveal slices from verified individual human scores."""
import csv
import hashlib
import json
import math
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    indexed = {r['sample_id']: r for r in rows}
    if len(indexed) != len(rows):
        raise ValueError('duplicate sample IDs')
    return indexed


def question_bin(count):
    if type(count) is not int or count < 0:
        raise ValueError('invalid question count')
    return '0' if count == 0 else '1-3' if count <= 3 else '4-6' if count <= 6 else '7+'


def spread_bin(value):
    if not math.isfinite(value) or value < 0:
        raise ValueError('invalid human spread')
    return '0' if value == 0 else '(0,0.125]' if value <= .125 else '(0.125,0.25]' if value <= .25 else '>0.25'


def summarize(rows):
    n = len(rows)
    agreement = [r for r in rows if r['agreement']]
    return dict(images=n, prompt_clusters=len({r['prompt_group'] for r in rows}),
                mean_absolute_error=statistics.fmean(r['error'] for r in rows) if n else None,
                error_events=sum(r['event'] for r in rows),
                error_rate=sum(r['event'] for r in rows)/n if n else None,
                agreement_images=len(agreement), common_error_events=sum(r['common'] for r in rows),
                common_error_rate_all=sum(r['common'] for r in rows)/n if n else None,
                common_error_rate_agreement=sum(r['common'] for r in agreement)/len(agreement) if agreement else None)


def main():
    paths = dict(raw=ROOT / 'data/raw/evalmuse/train_list.json',
                 manifest=ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
                 labels=ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv',
                 features=ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
                 protocol=ROOT / 'research/exploratory_error_slices_protocol_v1.md')
    manifest, labels, features = [read(paths[k]) for k in ('manifest', 'labels', 'features')]
    if len(manifest) != 2600 or set(manifest) != set(labels) or set(manifest) != set(features):
        raise ValueError('frozen test identities mismatch')
    raw = json.loads(paths['raw'].read_text(encoding='utf-8'))
    by_path = {r['img_path'].replace('\\', '/'): r for r in raw}
    if len(by_path) != len(raw):
        raise ValueError('ambiguous raw image paths')
    private = []
    for sid, row in manifest.items():
        source = by_path[row['img_path'].replace('\\', '/')]
        values = source['total_score']
        if source['prompt'] != row['prompt'] or str(source['prompt_id']) != row['prompt_group']:
            raise ValueError('source prompt mismatch')
        if not isinstance(values, list) or not values or any(type(v) not in (int, float) or not math.isfinite(v) or not 1 <= v <= 5 for v in values):
            raise ValueError('invalid individual scores')
        human = statistics.fmean(values)
        if int(labels[sid]['human_rater_count']) != len(values) or abs(float(labels[sid]['human_score_raw_1_5'])-human) > 1e-6 or abs(float(labels[sid]['human_score_01'])-(human-1)/4) > 1e-6:
            raise ValueError('frozen reference mismatch')
        feature = features[sid]
        first, second, target = [float(feature[k]) for k in ('judge_1_score', 'judge_2_score', 'audited_score')]
        if any(not math.isfinite(v) or not 0 <= v <= 1 for v in (first, second, target)) or abs(target-(first+second)/2) > 1e-10:
            raise ValueError('invalid original target')
        y = float(labels[sid]['human_score_01'])
        agreement = abs(first-second) <= .10
        normalized = [(v-1)/4 for v in values]
        private.append(dict(sample_id=sid, prompt_group=row['prompt_group'], pool=row['experiment_pool'],
                            generator=row['generator'], rater_count=str(len(values)),
                            question_count_bin=question_bin(int(feature['atomic_question_count'])),
                            human_spread_bin=spread_bin(statistics.pstdev(normalized)),
                            human_std=statistics.pstdev(normalized), human_range=max(normalized)-min(normalized),
                            error=abs(target-y), event=abs(target-y) > .25, agreement=agreement,
                            common=agreement and abs(first-y) > .25 and abs(second-y) > .25 and (first-y)*(second-y) > 0))
    records = []
    dimensions = dict(question_count_bin=['0', '1-3', '4-6', '7+'],
                      human_spread_bin=['0', '(0,0.125]', '(0.125,0.25]', '>0.25'],
                      rater_count=sorted({r['rater_count'] for r in private}),
                      generator=sorted({r['generator'] for r in private}))
    for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
        subset = [r for r in private if pool == 'all' or r['pool'] == pool]
        records.append(dict(pool=pool, dimension='overall', slice='all', **summarize(subset)))
        for dimension, bins in dimensions.items():
            for bin_name in bins:
                records.append(dict(pool=pool, dimension=dimension, slice=bin_name,
                                    **summarize([r for r in subset if r[dimension] == bin_name])))
    for path, rows in ((ROOT / 'Temp/exploratory-error-slice-private-rows.csv', private),
                       (ROOT / 'research/artifacts/exploratory_error_slices.csv', records)):
        with path.open('x', encoding='utf-8', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
    receipt = dict(analysis_status='exploratory_post_reveal_descriptive', images_verified=len(private),
                   aggregate_rows=len(records), individual_scores_read=True,
                   sources_sha256={k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()})
    with (ROOT / 'research/artifacts/exploratory_error_slices_provenance.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
