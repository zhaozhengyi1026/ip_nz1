"""Reconstruct ranked IDs independently of select_for_audit implementation."""
from bisect import bisect_left, bisect_right
import math
import random


def ranks(values):
    ordered = sorted(values)
    if len(ordered) < 2:
        return [0.0] * len(ordered)
    return [(bisect_left(ordered,v)+bisect_right(ordered,v)-1)/2/(len(ordered)-1) for v in values]


def independent_ids(rows, method, budget, seed):
    good = [r for r in rows if r['atomic_failure'].lower() == 'false']
    bad = [r for r in rows if r['atomic_failure'].lower() == 'true']
    if len(good)+len(bad) != len(rows):
        raise ValueError('invalid failure flag')
    bad_count = min(len(bad), math.floor(budget*len(bad)/len(rows)+.5))
    good_count = min(len(good), budget-bad_count)
    bad_count = budget-good_count
    if method == 'random':
        ordered = list(good)
        random.Random(seed).shuffle(ordered)
    else:
        if method == 'combined':
            d = ranks([float(r['disagreement']) for r in good])
            c = ranks([float(r['discrepancy']) for r in good])
            values = [.25*x+.75*y for x,y in zip(d,c)]
        else:
            field = {'disagreement':'disagreement','complexity':'complexity',
                'atomic_only':'atomic_risk','discrepancy':'discrepancy'}[method]
            values = [float(r[field]) for r in good]
        ordered = [r for r,_ in sorted(zip(good,values), key=lambda pair:(-pair[1],pair[0]['sample_id']))]
    failures = list(bad)
    random.Random(6910).shuffle(failures)
    return [r['sample_id'] for r in ordered[:good_count]+failures[:bad_count]]


def verify_rankings(saved, features, manifest):
    for entry in saved['selections']:
        rows = [features[r['sample_id']] for r in manifest if entry['pool']=='all'
            or r['experiment_pool']==entry['pool']]
        expected = independent_ids(rows, entry['method'], entry['budget'], entry['seed'] or 6910)
        if expected != entry['selected_ids']:
            raise ValueError('independent ranked ID verification failed')
    return len(saved['selections'])
