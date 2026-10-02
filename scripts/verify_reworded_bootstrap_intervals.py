"""Rebuild prompt bootstrap intervals without production paired/percentile helpers."""
import csv
from functools import lru_cache
import json
import math
from pathlib import Path
import random
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


@lru_cache(maxsize=12)
def samples(count):
    rng = random.Random(6910)
    return np.array([[rng.randrange(count) for _ in range(count)] for _ in range(2000)], dtype=np.int32)


def read(path):
    with path.open(encoding='utf-8', newline='') as handle:
        return {r['sample_id']: r for r in csv.DictReader(handle)}


def main():
    features = read(ROOT / 'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv')
    labels = read(ROOT / 'research/artifacts/evalmuse_test_2600_hidden_labels.csv')
    freeze = json.loads((ROOT / 'Temp/question-generation-production-629825/reworded-selection-freeze.json').read_text(encoding='utf-8'))
    receipt = json.loads((ROOT / 'research/artifacts/exploratory_reworded_bootstrap.json').read_text(encoding='utf-8'))
    key = lambda r: tuple(r[k] for k in ('threshold','calibration','pool','scope','fraction'))
    entries = {key(r): r for r in freeze['selections']}
    seen = set()
    for result in receipt['comparisons']:
        config = key(result)
        if config in seen:
            raise ValueError('duplicate comparison')
        seen.add(config)
        entry = entries[config]
        names = sorted({features[sid]['prompt_group'] for sid in entry['pool_ids']})
        grouped = {name: np.zeros(8) for name in names}
        a, b = [set(entry['selected'][k]) for k in ('reworded','original')]
        for sid in entry['pool_ids']:
            error = abs(float(features[sid]['audited_score'])-float(labels[sid]['human_score_01']))
            event = int(error > .25)
            grouped[features[sid]['prompt_group']] += [event,error,int(sid in a),int(sid in b),
                                                       event if sid in a else 0,event if sid in b else 0,
                                                       error if sid in a else 0,error if sid in b else 0]
        # Directly sum resampled cluster vectors rather than multiplying draw counts.
        stats = np.array([grouped[name] for name in names])
        draws = samples(len(names))
        resampled = np.empty((2000,8))
        for start in range(0,2000,50):
            resampled[start:start+50] = stats[draws[start:start+50]].sum(axis=1)
        if result['cluster_count'] != len(names) or result['pool_size'] != len(entry['pool_ids']):
            raise ValueError('bootstrap pool mismatch')
        for field, na, nb, da, db in (('error_recall',4,5,0,0),('precision',4,5,2,3),
                                     ('captured_error_mass_fraction',6,7,1,1)):
            valid = (resampled[:,da]>0) & (resampled[:,db]>0)
            delta = resampled[valid,na]/resampled[valid,da]-resampled[valid,nb]/resampled[valid,db]
            bounds = np.quantile(delta,[.025,.975],method='linear') if len(delta) else [None,None]
            stored = result['metrics'][field]
            if stored['valid_replicates'] != len(delta) or stored['skipped_replicates'] != 2000-len(delta):
                raise ValueError('replicate count mismatch')
            for name, value in zip(('ci95_low','ci95_high'),bounds):
                if value is None and stored[name] is not None or value is not None and not math.isclose(value,stored[name],rel_tol=0,abs_tol=1e-10):
                    raise ValueError('independent bootstrap interval mismatch')
    if seen != set(entries) or len(seen) != 108:
        raise ValueError('incomplete bootstrap coverage')
    print(json.dumps(dict(valid=True, comparisons_verified=108, metric_intervals_verified=324,
                          replicates_each=2000, production_bootstrap_helpers_used=False)))


if __name__ == '__main__':
    main()
