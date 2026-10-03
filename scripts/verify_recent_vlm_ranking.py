"""Independently reproduce frozen acquisition using SciPy/NumPy, without labels."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.special import expit


def main():
    parser = argparse.ArgumentParser()
    for name in ('qwen','gemma','freeze','manifest','selections'):
        parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    freeze = json.loads(args.freeze.read_text(encoding='utf-8'))
    selection = json.loads(args.selections.read_text(encoding='utf-8'))
    if selection['stage_freeze_sha256'] != digest(args.freeze): raise ValueError('freeze mismatch')
    if selection['human_labels_read'] is not False: raise ValueError('label access')
    with args.manifest.open(encoding='utf-8-sig',newline='') as handle:
        manifest = {r['sample_id']:r for r in csv.DictReader(handle)}
    scores = {}
    for name,run in (('qwen38',args.qwen),('gemma4',args.gemma)):
        if selection['provenance'][name]['scores_sha256'] != digest(run/'scores.jsonl'):
            raise ValueError('score provenance mismatch')
        rows = [json.loads(line) for line in (run/'scores.jsonl').read_text().splitlines()]
        ids = [r['sample_id'] for r in rows]
        if len(ids)!=2600 or len(set(ids))!=2600 or set(ids)!=set(manifest):
            raise ValueError('membership mismatch')
        values = np.array([r['normalized_yes'] for r in rows])
        cal = freeze['models'][name]['calibrator']
        if cal['method']=='logistic': mapped = expit(cal['intercept']+cal['slope']*values)
        elif cal['method']=='isotonic': mapped = np.interp(values,cal['x_thresholds'],cal['y_thresholds'])
        else: raise ValueError('unknown calibrator')
        scores[name] = dict(zip(ids,mapped))
    expected_cells = {(pool,fraction) for pool in ('all','test_seen_generators','test_heldout_generator')
                      for fraction in (.05,.10,.20)}
    observed = [(c['pool'],c['fraction']) for c in selection['selections']]
    if len(observed)!=9 or set(observed)!=expected_cells: raise ValueError('grid mismatch')
    for cell in selection['selections']:
        members = [k for k,row in manifest.items() if cell['pool']=='all' or row['experiment_pool']==cell['pool']]
        ranked = sorted(members,key=lambda k:(-abs(scores['qwen38'][k]-scores['gemma4'][k]),k))
        budget = int(len(members)*cell['fraction']+.5)
        if cell['budget']!=budget or cell['sample_ids']!=ranked[:budget]:
            raise ValueError('independent ranking mismatch')
    print(json.dumps(dict(verified_cells=9,human_labels_read=False,
                         selections_sha256=digest(args.selections))))


if __name__ == '__main__': main()
