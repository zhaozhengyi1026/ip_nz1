"""Independently reconstruct label-free reworded-question selections."""
import argparse
import csv
import hashlib
import itertools
import json
import math
from pathlib import Path
from atomic_availability import paired_unavailable_ids
from calibrate_automatic_features import predict
from question_generation_channel import verify_mapping
from verify_atomic_probability_aggregates import verify as verify_probabilities
from verify_atomic_question_membership import verify as verify_questions

ROOT = Path(__file__).resolve().parents[1]


def read_rows(path):
    with path.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    indexed = {r['sample_id']: r for r in rows}
    if len(indexed) != len(rows) or '' in indexed:
        raise ValueError('duplicate or empty sample IDs')
    return indexed


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--base', type=Path, default=ROOT / 'Temp/question-generation-production-629825')
    args = parser.parse_args()
    paths = dict(original=ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
                 manifest=ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
                 old=ROOT / 'research/artifacts/qwen3vl-atomic-test-2600-625151.json',
                 old_questions=ROOT / 'research/artifacts/qwen3vl-atomic-claim-questions-test-final.json',
                 new=args.base / 'test/qwen-reworded-atomic.json',
                 new_questions=args.base / 'test/reworded-questions.json',
                 old_map=ROOT / 'Temp/exploratory-production-627809/qwen-atomic-calibration.json',
                 new_map=args.base / 'reworded-calibration.json',
                 protocol=ROOT / 'research/exploratory_question_generation_protocol_v1.md')
    freeze = json.loads((args.base / 'reworded-selection-freeze.json').read_text(encoding='utf-8'))
    if freeze['test_labels_read'] is not False or freeze['analysis_status'] != 'exploratory_post_reveal_question_generation':
        raise ValueError('analysis provenance mismatch')
    if freeze['source_sha256'] != {k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()}:
        raise ValueError('source hash mismatch')
    original, manifest = [read_rows(paths[k]) for k in ('original', 'manifest')]
    data = {k: json.loads(paths[k].read_text(encoding='utf-8')) for k in ('old', 'new', 'old_map', 'new_map')}
    verify_mapping(data['new_map'], data['new'], paths['new_questions'].read_bytes())
    for channel in ('old', 'new'):
        question_bytes = paths[channel + '_questions'].read_bytes()
        verify_questions(data[channel], json.loads(question_bytes), list(manifest.values()), question_bytes)
    raw = {}
    for channel in ('old', 'new'):
        verify_probabilities(data[channel])
        rows = data[channel]['results']
        raw[channel] = {r['sample_id']: r for r in rows}
        if data[channel]['failures'] or len(rows) != 2600 or len(raw[channel]) != len(rows):
            raise ValueError('incomplete or duplicate scoring rows')
        mapping = data[channel + '_map']
        if mapping['test_labels_read'] is not False or mapping['calibration_method'] != 'fixed_isotonic':
            raise ValueError('development-only calibration required')
    if len(original) != 2600 or any(set(v) != set(original) for v in (manifest, *raw.values())):
        raise ValueError('sample membership mismatch')
    for row in original.values():
        target = (float(row['judge_1_score']) + float(row['judge_2_score'])) / 2
        if not math.isclose(target, float(row['audited_score']), abs_tol=1e-12):
            raise ValueError('original audited target changed')
    missing = {t: paired_unavailable_ids(data['old']['results'], data['new']['results'], t) for t in (.1, .5, .9)}
    required = set(itertools.product((.1, .5, .9), ('identity', 'isotonic'),
                   ('all', 'test_seen_generators', 'test_heldout_generator'),
                   ('with_shared_fallback', 'common_available_only'), (.05, .1, .2)))
    seen = set()
    for entry in freeze['selections']:
        key = tuple(entry[k] for k in ('threshold', 'calibration', 'pool', 'scope', 'fraction'))
        if key not in required or key in seen:
            raise ValueError('unknown or duplicate configuration')
        seen.add(key)
        threshold, calibration, pool, scope, fraction = key
        full = [sid for sid in original if pool == 'all' or manifest[sid]['experiment_pool'] == pool]
        ids = [sid for sid in full if scope == 'with_shared_fallback' or sid not in missing[threshold]]
        budget = math.ceil(len(ids) * fraction)
        if not ids or entry['pool_ids'] != ids or entry['budget'] != budget:
            raise ValueError('pool or budget mismatch')
        if entry['union_unavailable_count'] != len(set(full) & missing[threshold]):
            raise ValueError('paired missingness mismatch')
        if set(entry['selected']) != {'original', 'reworded'}:
            raise ValueError('selection channels mismatch')
        for name, channel in (('original', 'old'), ('reworded', 'new')):
            scores = {}
            for sid in ids:
                row = original[sid]
                if sid in missing[threshold]:
                    score = abs(float(row['judge_1_score']) - float(row['judge_2_score']))
                else:
                    value = raw[channel][sid]['atomic_mean_raw']
                    if calibration == 'isotonic':
                        value = predict(data[channel + '_map']['model'], value)
                    score = abs(float(row['audited_score']) - value)
                if not math.isfinite(score):
                    raise ValueError('nonfinite ranking score')
                scores[sid] = score
            if entry['selected'][name] != sorted(ids, key=lambda sid: (-scores[sid], sid))[:budget]:
                raise ValueError('independent ranking mismatch')
    if seen != required:
        raise ValueError('incomplete configuration coverage')
    print(json.dumps(dict(valid=True, selection_pairs_verified=len(seen), human_labels_read=False)))


if __name__ == '__main__':
    main()
