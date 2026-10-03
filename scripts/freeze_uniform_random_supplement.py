"""Freeze post-reveal whole-pool uniform random IDs, without reading labels."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import random

SEEDS=tuple(range(6910,7010))
FRACTIONS=(.05,.10,.20)


def selections(rows):
    ids=[r['sample_id'] for r in rows]
    if len(ids)!=len(set(ids)) or len(ids)!=2600:
        raise ValueError('expected 2600 unique test rows')
    if any('human_score_01' in r or 'label' in r for r in rows):
        raise ValueError('manifest must not contain human labels')
    pool_names=sorted({r['experiment_pool'] for r in rows})
    if len(pool_names)!=2:
        raise ValueError('expected seen and heldout pool names')
    pools={'all':sorted(ids)}
    pools.update({p:sorted(r['sample_id'] for r in rows if r['experiment_pool']==p) for p in pool_names})
    output=[]
    for pool,members in pools.items():
        for fraction in FRACTIONS:
            budget=int(len(members)*fraction+.5)
            for seed in SEEDS:
                selected=random.Random(seed).sample(members,budget)
                output.append(dict(pool=pool,fraction=fraction,budget=budget,
                                   seed=seed,sample_ids=selected))
    return output


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists():
        raise FileExistsError('use a fresh selection output')
    with args.manifest.open(encoding='utf-8',newline='') as handle:
        rows=list(csv.DictReader(handle))
    # The original source has development rows; never sample those.
    rows=[r for r in rows if r['experiment_pool']!='development']
    groups=selections(rows)
    receipt=dict(analysis_status='post_reveal_uniform_random_supplement',
                 human_labels_read=False,original_selections_modified=False,
                 manifest_sha256=hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
                 implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 rule='random.Random(seed).sample(sorted(pool_ids), budget); no missingness stratum',
                 selections=groups)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2)
    print(json.dumps(dict(selection_groups=len(groups),human_labels_read=False,
                         output_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))


if __name__=='__main__':
    main()
