"""Development-only fixed response-entropy gate, not low-score confidence."""
import hashlib
import json
import math
from pathlib import Path
import numpy as np
try:
    from .evaluate_audit_selection import read_unique
    from .bootstrap_exploratory_sensitivity import draws
    from .bootstrap_audit_difference import percentile
except ImportError:
    from evaluate_audit_selection import read_unique
    from bootstrap_exploratory_sensitivity import draws
    from bootstrap_audit_difference import percentile

ROOT = Path(__file__).resolve().parents[1]


def entropy(p):
    if type(p) not in (int, float) or not math.isfinite(p) or not 0 <= p <= 1:
        raise ValueError('invalid binary response probability')
    return 0. if p in (0., 1.) else -(p*math.log(p)+(1-p)*math.log1p(-p))/math.log(2)


def main():
    paths = dict(features=ROOT / 'research/artifacts/evalmuse_replacement_400_calibrated_automatic_features.csv',
                 labels=ROOT / 'research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv',
                 protocol=ROOT / 'research/exploratory_uncertainty_gate_v1.md')
    features, labels = read_unique(paths['features']), read_unique(paths['labels'])
    if len(features) != 400 or set(features) != set(labels):
        raise ValueError('fixed development IDs required')
    scores = {sid: sum(entropy(float(row[k])) for k in ('judge_1_score_raw', 'judge_2_score_raw'))/2
              for sid, row in features.items()}
    ranked = sorted(features, key=lambda sid: (-scores[sid], sid))
    names = sorted({r['prompt_group'] for r in features.values()})
    groups = {name: i for i, name in enumerate(names)}
    reports = []
    for fraction in (.05, .1, .2):
        selected = set(ranked[:math.ceil(400*fraction)])
        stats = np.zeros((len(names), 2))
        for sid, row in features.items():
            event = abs(float(row['audited_score'])-float(labels[sid]['human_score_01'])) > .25
            stats[groups[row['prompt_group']]] += (event, event and sid in selected)
        observed = stats.sum(axis=0)
        sampled = draws(len(names), 2000, 6910) @ stats
        differences = [float(r[1]/r[0]-fraction) for r in sampled if r[0] > 0]
        reports.append(dict(fraction=fraction, budget=len(selected), events=int(observed[0]),
                            captured_events=int(observed[1]), error_recall=float(observed[1]/observed[0]) if observed[0] else None,
                            expected_uniform_random_recall=fraction,
                            difference_ci95_low=percentile(differences, .025) if differences else None,
                            difference_ci95_high=percentile(differences, .975) if differences else None))
    primary = reports[1]
    passed = bool(primary['difference_ci95_low'] is not None and primary['difference_ci95_low'] > 0)
    receipt = dict(analysis_status='exploratory_post_reveal_development_only', test_labels_read=False,
                   signal='mean normalized binary response entropy; not calibrated error confidence',
                   primary_budget=.1, gate_passed=passed, reports=reports,
                   sources_sha256={k: hashlib.sha256(p.read_bytes()).hexdigest() for k, p in paths.items()})
    with (ROOT / 'research/artifacts/exploratory_response_entropy_development_gate.json').open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
