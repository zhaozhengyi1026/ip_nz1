"""Independent NumPy endpoint and paired cluster-bootstrap reproduction."""
import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path
import numpy as np


def load_csv(path):
    with path.open(encoding='utf-8-sig',newline='') as handle:
        rows = list(csv.DictReader(handle))
    result = {row['sample_id']:row for row in rows}
    if len(result)!=len(rows): raise ValueError('duplicate input ID')
    return result


def close(actual, expected):
    if not math.isclose(float(actual),float(expected),abs_tol=1e-10,rel_tol=1e-10):
        raise ValueError(f'independent metric mismatch: {actual} versus {expected}')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--selections',type=Path,required=True)
    parser.add_argument('--evaluation',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    root = Path('research/artifacts')
    features = load_csv(root/'evalmuse_test_2600_calibrated_automatic_features.csv')
    labels = load_csv(root/'evalmuse_test_2600_hidden_labels.csv')
    manifest = load_csv(root/'evalmuse_test_2600_manifest.csv')
    if set(features)!=set(labels) or set(features)!=set(manifest): raise ValueError('membership mismatch')
    selections = json.loads(args.selections.read_text())
    evaluation = json.loads(args.evaluation.read_text())
    old = json.loads((root/'evalmuse_test_2600_selection_freeze.json').read_text())
    pool_map = dict(all='all',test_seen_generators='seen_generators',test_heldout_generator='heldout_generator')
    budget_map = {.05:'b05',.10:'b10',.20:'b20'}
    cells = {(c['pool'],c['fraction']):c for c in selections['selections']}
    if len(cells)!=9 or len(evaluation['results'])!=9: raise ValueError('grid mismatch')
    checks = 0
    for result in evaluation['results']:
        pool, fraction = result['pool'],result['fraction']
        ids = sorted(k for k,row in manifest.items() if pool=='all' or row['experiment_pool']==pool)
        chosen = set(cells[(pool,fraction)]['sample_ids'])
        y = np.array([float(labels[k]['human_score_01']) for k in ids])
        error = np.abs(np.array([float(features[k]['audited_score']) for k in ids])-y)
        event = error>.25
        selected = np.array([k in chosen for k in ids])
        s1 = np.array([float(features[k]['judge_1_score']) for k in ids])
        s2 = np.array([float(features[k]['judge_2_score']) for k in ids])
        agreement = np.abs(s1-s2)<=.10
        common = agreement & (np.abs(s1-y)>.25) & (np.abs(s2-y)>.25) & ((s1-y)*(s2-y)>0)
        calculated = dict(pool_size=len(ids),budget=int(selected.sum()),error_events=int(event.sum()),
            captured_error_events=int((event&selected).sum()),
            error_recall=(event&selected).sum()/event.sum(),precision=(event&selected).sum()/selected.sum(),
            total_error_mass=error.sum(),captured_error_mass=error[selected].sum(),
            captured_error_mass_fraction=error[selected].sum()/error.sum(),
            unselected_mean_error=error[~selected].mean(),agreement_region_size=int(agreement.sum()),
            common_error_events=int(common.sum()),captured_common_error_events=int((common&selected).sum()),
            common_error_recall=(common&selected).sum()/common.sum())
        for name,value in calculated.items(): close(value,result['endpoints'][name]); checks+=1
        groups = defaultdict(list)
        for i,k in enumerate(ids): groups[features[k]['prompt_group']].append(i)
        group_names = sorted(groups)
        controls = old['pools'][pool_map[pool]]['budgets'][budget_map[fraction]]['deterministic']
        for control in ('disagreement','discrepancy'):
            other = np.array([k in set(controls[control]) for k in ids])
            matrix = np.array([[event[ix].sum(),error[ix].sum(),selected[ix].sum(),
                (event[ix]&selected[ix]).sum(),error[ix][selected[ix]].sum(),other[ix].sum(),
                (event[ix]&other[ix]).sum(),error[ix][other[ix]].sum()]
                for group in group_names for ix in [groups[group]]])
            rng = random.Random(6910)
            differences = []
            for _ in range(2000):
                draws = [rng.randrange(len(group_names)) for _ in group_names]
                total = matrix[draws].sum(axis=0)
                differences.append([total[3]/total[0]-total[6]/total[0],
                    total[3]/total[2]-total[6]/total[5],total[4]/total[1]-total[7]/total[1]])
            bounds = np.quantile(np.array(differences),[.025,.975],axis=0)
            observed = [calculated['error_recall']-(event&other).sum()/event.sum(),
                calculated['precision']-(event&other).sum()/other.sum(),
                calculated['captured_error_mass_fraction']-error[other].sum()/error.sum()]
            for i,name in enumerate(('error_recall','precision','captured_error_mass_fraction')):
                metric = result['contrasts'][control]['metrics'][name]
                close(observed[i],metric['difference_a_minus_b'])
                close(bounds[0,i],metric['ci95_low']); close(bounds[1,i],metric['ci95_high']); checks+=3
    report = dict(verified_cells=9,independent_numeric_checks=checks,bootstrap_replicates=2000,
                  seed=6910,implementation='NumPy grouped sums; no project metric/bootstrap imports',passed=True)
    with args.output.open('x',encoding='utf-8') as handle: json.dump(report,handle,indent=2)
    print(json.dumps(report))


if __name__ == '__main__': main()
