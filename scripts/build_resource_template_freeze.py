"""Freeze resource/template rankings without loading human labels."""
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
from build_exploratory_selection_freeze import read
from resource_template_signals import signals
from select_for_audit import select

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'Temp/resource-template-production-628291'
OLD = ROOT / 'Temp/exploratory-production-627809'


def input_paths():
    return {
        'original': ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
        'manifest': ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
        'qwen_alternative': OLD / 'qwen-test-calibrated.csv',
        'gemma_alternative': OLD / 'gemma-test-calibrated.csv',
        'original_wrapper': OLD / 'qwen-atomic-test-calibrated.csv',
        'qwen_verification': BASE / 'qwen-verification-test-calibrated.csv',
        'gemma_verification': BASE / 'gemma-verification-test-calibrated.csv',
        'verification_wrapper': BASE / 'qwen-verification-atomic-test-calibrated.csv',
    }


def main():
    paths = input_paths()
    inputs = {key: read(path) for key, path in paths.items()}
    ids = set(inputs['manifest'])
    if len(ids) != 2600 or any(set(rows) != ids for rows in inputs.values()):
        raise ValueError('expected identical 2600 unique IDs')
    features = []
    for sid, manifest in inputs['manifest'].items():
        row = inputs['original'][sid]
        wrappers = [inputs[key][sid] for key in ('original_wrapper', 'verification_wrapper')]
        for wrapper in wrappers:
            if wrapper['available'] not in ('True', 'False'):
                raise ValueError('invalid availability flag')
        available = [w['available'] == 'True' for w in wrappers]
        holistic = [float(row[key]) for key in ('judge_1_score', 'judge_2_score')]
        holistic += [float(inputs[key][sid]['calibrated_score']) for key in
                     ('qwen_alternative', 'gemma_alternative', 'qwen_verification', 'gemma_verification')]
        scores = signals(holistic, float(row['atomic_score']) if available[0] else None,
                         float(wrappers[0]['calibrated_score']) if available[0] else None,
                         float(wrappers[1]['calibrated_score']) if available[1] else None,
                         int(row['atomic_question_count']))
        if abs(scores['audited_score'] - float(row['audited_score'])) > 1e-10:
            raise ValueError('original audited target changed')
        features.append({'sample_id': sid, 'prompt_group': manifest['prompt_group'],
                         'experiment_pool': manifest['experiment_pool'],
                         'original_wrapper_available': available[0],
                         'verification_wrapper_available': available[1], **scores})
    selections = []
    for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
        rows = [r for r in features if pool == 'all' or r['experiment_pool'] == pool]
        for fraction in (.05, .10, .20):
            budget = math.ceil(len(rows) * fraction)
            for method in scores:
                if method == 'audited_score':
                    continue
                ranked = sorted(rows, key=lambda r: (-r[method], r['sample_id']))
                selections.append(dict(pool=pool, fraction=fraction, budget=budget,
                                       method=method, selected_ids=[r['sample_id'] for r in ranked[:budget]]))
            formal = select([inputs['original'][r['sample_id']] for r in rows],
                            'discrepancy', budget, seed=6910, alpha=.25)
            selections.append(dict(pool=pool, fraction=fraction, budget=budget,
                                   method='original_full_discrepancy',
                                   selected_ids=[r['sample_id'] for r in formal]))
    feature_path = BASE / 'resource-features.csv'
    with feature_path.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(features[0]))
        writer.writeheader()
        writer.writerows(features)
    digest = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    receipt = dict(analysis_status='exploratory_post_reveal_resource_template',
                   created_utc=datetime.now(timezone.utc).isoformat(),
                   human_labels_read_by_builder=False, rows=len(features),
                   input_sha256={k: digest(p) for k, p in paths.items()},
                   feature_sha256=digest(feature_path), implementation_sha256=digest(Path(__file__)),
                   signals_sha256=digest(ROOT / 'scripts/resource_template_signals.py'),
                   selections=selections)
    with (BASE / 'resource-selection-freeze.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps({'rows': len(features), 'selection_groups': len(selections),
                      'human_labels_read': False}))


if __name__ == '__main__':
    main()
