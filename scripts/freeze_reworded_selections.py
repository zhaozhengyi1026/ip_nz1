"""Freeze original/reworded question selections without reading test labels."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from evaluate_audit_selection import read_unique
from exploratory_backend_sensitivity import backend_scores
from question_generation_channel import verify_mapping

ROOT = Path(__file__).resolve().parents[1]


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
    original, manifest = [read_unique(paths[k]) for k in ('original', 'manifest')]
    data = {k: json.loads(paths[k].read_text(encoding='utf-8')) for k in ('old', 'new', 'old_map', 'new_map')}
    verify_mapping(data['new_map'], data['new'], paths['new_questions'].read_bytes())
    for key in ('old', 'new'):
        if data[key]['failures'] or len(data[key]['results']) != 2600:
            raise ValueError('complete successful test scoring required')
    for key in ('old_map', 'new_map'):
        if data[key].get('test_labels_read') is not False or data[key].get('calibration_method') != 'fixed_isotonic':
            raise ValueError('fixed development-only maps required')
    raw = {k: {r['sample_id']: r for r in data[k]['results']} for k in ('old', 'new')}
    if len(original) != 2600 or any(set(v) != set(original) for v in (manifest, *raw.values())):
        raise ValueError('test IDs mismatch')
    entries = []
    for threshold in (.1, .5, .9):
        for calibration in ('identity', 'isotonic'):
            scores = {sid: backend_scores(row, raw['old'][sid], raw['new'][sid],
                       data['old_map']['model'], data['new_map']['model'], threshold, calibration)
                      for sid, row in original.items()}
            for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
                full = [sid for sid in original if pool == 'all' or manifest[sid]['experiment_pool'] == pool]
                for scope in ('with_shared_fallback', 'common_available_only'):
                    ids = [sid for sid in full if scope == 'with_shared_fallback' or scores[sid][2]]
                    if not ids:
                        raise ValueError('empty paired pool')
                    for fraction in (.05, .1, .2):
                        budget = math.ceil(len(ids)*fraction)
                        selected = {name: sorted(ids, key=lambda sid: (-scores[sid][i], sid))[:budget]
                                    for i, name in enumerate(('original', 'reworded'))}
                        entries.append(dict(threshold=threshold, calibration=calibration, pool=pool,
                                            scope=scope, fraction=fraction, budget=budget, pool_ids=ids,
                                            union_unavailable_count=sum(not scores[sid][2] for sid in full), selected=selected))
    freeze = dict(analysis_status='exploratory_post_reveal_question_generation', test_labels_read=False,
                  original_audited_target='unchanged original calibrated holistic mean',
                  source_sha256={k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()},
                  implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), selections=entries)
    with (args.base / 'reworded-selection-freeze.json').open('x', encoding='utf-8') as handle:
        json.dump(freeze, handle, indent=2)
    print(json.dumps(dict(selection_pairs=len(entries), test_labels_read=False)))


if __name__ == '__main__':
    main()
