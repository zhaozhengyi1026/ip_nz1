"""Independent SciPy/sklearn numerical check, not importing project fitters."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from sklearn.isotonic import IsotonicRegression


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--analysis', type=Path, required=True)
    args = parser.parse_args()
    report = json.loads(args.analysis.read_text(encoding='utf-8'))
    scores_path = args.run / 'scores.jsonl'
    if hashlib.sha256(scores_path.read_bytes()).hexdigest() != report['scores_sha256']:
        raise ValueError('scores hash mismatch')
    scores = {r['sample_id']: r for r in
              map(json.loads, scores_path.read_text(encoding='utf-8').splitlines())}
    with Path('research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv').open(
            encoding='utf-8-sig', newline='') as handle:
        labels = {r['sample_id']: float(r['human_score_01']) for r in csv.DictReader(handle)}
    if len(scores) != 400 or set(scores) != set(labels):
        raise ValueError('membership mismatch')
    ids = sorted(scores)
    x, y = np.array([scores[k]['normalized_yes'] for k in ids]), np.array([labels[k] for k in ids])
    folds = np.array([int.from_bytes(hashlib.sha256(f'6910:{k}'.encode()).digest()[:8], 'big') % 5
                      for k in ids])
    predictions = {'identity': x, 'isotonic': np.zeros(400), 'logistic': np.zeros(400)}
    for fold in range(5):
        train, held = folds != fold, folds == fold
        xt, yt = x[train], y[train]
        iso = IsotonicRegression(out_of_bounds='clip').fit(xt, yt)
        predictions['isotonic'][held] = iso.predict(x[held])
        def objective(params):
            z = params[0] + params[1] * xt
            return np.sum(np.logaddexp(0, z) - yt*z) + .5e-8*params[1]**2
        def gradient(params):
            difference = expit(params[0] + params[1]*xt) - yt
            return np.array([difference.sum(), difference @ xt + 1e-8*params[1]])
        mean = np.clip(yt.mean(), 1e-6, 1-1e-6)
        fit = minimize(objective, [np.log(mean/(1-mean)), 0], jac=gradient,
                       bounds=[(None, None), (0, None)], method='L-BFGS-B',
                       options={'ftol': 1e-14, 'gtol': 1e-9, 'maxiter': 1000})
        if not fit.success:
            raise ValueError(fit.message)
        predictions['logistic'][held] = expit(fit.x[0] + fit.x[1]*x[held])
    checked = {}
    for method, values in predictions.items():
        checked[method] = {'rmse': float(np.sqrt(np.mean((values-y)**2))),
                           'mae': float(np.mean(np.abs(values-y)))}
        for metric, value in checked[method].items():
            if abs(value-report['calibration']['candidates'][method][metric]) > 1e-5:
                raise ValueError(f'{method} {metric} mismatch')
    print(json.dumps({'independent_methods': 'SciPy constrained optimization / sklearn isotonic',
                      'absolute_metric_tolerance': 1e-5, 'verified_metrics': checked}, indent=2))


if __name__ == '__main__':
    main()
