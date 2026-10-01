"""Build and freeze post-reveal exploratory selections without reading labels."""
import csv
import hashlib
import json
import math
from datetime import datetime, timezone
from pathlib import Path
try:
    from .exploratory_signals import acquisition_signals
    from .select_for_audit import select
except ImportError:
    from exploratory_signals import acquisition_signals
    from select_for_audit import select

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'Temp/exploratory-production-627809'


def read(path):
    with path.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    indexed = {row['sample_id']: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f'duplicate IDs: {path}')
    return indexed


def main():
    paths = {
        'original': ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv',
        'manifest': ROOT / 'research/artifacts/evalmuse_test_2600_manifest.csv',
        'qwen_holistic': BASE / 'qwen-test-calibrated.csv',
        'gemma_holistic': BASE / 'gemma-test-calibrated.csv',
        'qwen_atomic': BASE / 'qwen-atomic-test-calibrated.csv',
        'gemma_atomic': BASE / 'gemma-atomic-test-calibrated.csv',
    }
    inputs = {key: read(path) for key, path in paths.items()}
    ids = set(inputs['manifest'])
    if len(ids) != 2600 or any(set(rows) != ids for rows in inputs.values()):
        raise ValueError('expected exactly the same 2600 sample IDs')
    features = []
    for sid, manifest in inputs['manifest'].items():
        original = inputs['original'][sid]
        qa, ga = inputs['qwen_atomic'][sid], inputs['gemma_atomic'][sid]
        qavailable, gavailable = qa['available'] == 'True', ga['available'] == 'True'
        scores = acquisition_signals(
            float(original['judge_1_score']), float(original['judge_2_score']),
            float(inputs['qwen_holistic'][sid]['calibrated_score']),
            float(inputs['gemma_holistic'][sid]['calibrated_score']),
            float(qa['calibrated_score']) if qavailable else None,
            float(ga['calibrated_score']) if gavailable else None,
            int(original['atomic_question_count']), not (qavailable and gavailable))
        # Compute control uses the ORIGINAL formal Qwen calibration. The new
        # development-only Qwen calibration belongs exclusively to backend tests.
        if qavailable and int(original['atomic_question_count']) >= 2:
            scores['call_budget_atomic'] = abs(scores['audited_score'] - float(original['atomic_score']))
        if abs(scores['audited_score'] - float(original['audited_score'])) > 1e-10:
            raise ValueError('original audited target changed')
        features.append({'sample_id': sid, 'prompt_group': manifest['prompt_group'],
                         'experiment_pool': manifest['experiment_pool'],
                         'qwen_atomic_available': qavailable,
                         'gemma_atomic_available': gavailable, **scores})
    methods = [key for key in scores if key != 'audited_score']
    selections = []
    for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
        rows = [row for row in features if pool == 'all' or row['experiment_pool'] == pool]
        for fraction in (0.05, 0.10, 0.20):
            budget = math.ceil(len(rows) * fraction)
            for method in methods:
                ranked = sorted(rows, key=lambda row: (-row[method], row['sample_id']))
                selections.append({'pool': pool, 'fraction': fraction, 'budget': budget,
                                   'method': method,
                                   'selected_ids': [row['sample_id'] for row in ranked[:budget]]})
            # Preserve the formal selector's separate atomic-failure stratum.
            original_rows = [inputs['original'][row['sample_id']] for row in rows]
            selections.append({'pool': pool, 'fraction': fraction, 'budget': budget,
                               'method': 'original_full_discrepancy',
                               'selected_ids': [row['sample_id'] for row in
                                                select(original_rows, 'discrepancy', budget, seed=6910, alpha=0.25)]})
    feature_path = BASE / 'exploratory-features.csv'
    with feature_path.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(features[0]))
        writer.writeheader()
        writer.writerows(features)
    receipt = {'analysis_status': 'exploratory_post_reveal_not_new_blind_test',
               'created_utc': datetime.now(timezone.utc).isoformat(),
               'human_labels_read_by_builder': False, 'rows': len(features),
               'tie_break': 'sample_id ascending',
               'compute_atomic_calibration': 'unchanged original formal calibration',
               'backend_atomic_calibration': 'new development-only isotonic per backend',
               'input_sha256': {key: hashlib.sha256(path.read_bytes()).hexdigest()
                                for key, path in paths.items()},
               'feature_sha256': hashlib.sha256(feature_path.read_bytes()).hexdigest(),
               'implementation_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
               'selections': selections}
    with (BASE / 'selection-freeze.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps({'rows': len(features), 'selection_groups': len(selections),
                      'human_labels_read': False,
                      'paired_unavailable': sum(not (r['qwen_atomic_available'] and r['gemma_atomic_available']) for r in features)}))


if __name__ == '__main__':
    main()
