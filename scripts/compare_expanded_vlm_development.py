"""Aggregate development-only pair diagnostics; never emits labels or IDs."""
import argparse
import csv
import json
from pathlib import Path
from scipy.stats import spearmanr
from check_expanded_vlm_canary import validate


def read_run(path):
    receipt = json.loads((path/'receipt.json').read_text(encoding='utf-8'))
    rows = [json.loads(line) for line in (path/'scores.jsonl').read_text(encoding='utf-8').splitlines()]
    validate(receipt, rows, 400)
    return receipt, {r['sample_id']: r for r in rows}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--qwen', type=Path, required=True)
    parser.add_argument('--gemma', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    qr, q = read_run(args.qwen)
    gr, g = read_run(args.gemma)
    with Path('research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv').open(
            encoding='utf-8-sig', newline='') as handle:
        label_rows = list(csv.DictReader(handle))
    y = {r['sample_id']: float(r['human_score_01']) for r in label_rows}
    if len(label_rows) != 400 or set(q) != set(g) or set(q) != set(y):
        raise ValueError('pair identity mismatch')
    ids = sorted(q)
    x1, x2, target = ([q[k]['normalized_yes'] for k in ids],
                      [g[k]['normalized_yes'] for k in ids], [y[k] for k in ids])
    result = {'status': 'post_reveal_development_only', 'rows': 400,
              'qwen_model': qr['model'], 'gemma_model': gr['model'],
              'qwen_revision': qr['revision'], 'gemma_revision': gr['revision'],
              'raw_qwen_target_spearman': float(spearmanr(x1,target).statistic),
              'raw_gemma_target_spearman': float(spearmanr(x2,target).statistic),
              'raw_pair_spearman': float(spearmanr(x1,x2).statistic),
              'binary_answer_agreement': sum(q[k]['answer'].strip().lower() == g[k]['answer'].strip().lower()
                                            for k in ids)/400,
              'raw_pair_mean_absolute_difference': sum(abs(a-b) for a,b in zip(x1,x2))/400,
              'test_labels_read': False, 'model_superiority_established': False}
    with args.output.open('x', encoding='utf-8') as handle: json.dump(result,handle,indent=2)
    print(json.dumps(result, indent=2))


if __name__ == '__main__': main()
