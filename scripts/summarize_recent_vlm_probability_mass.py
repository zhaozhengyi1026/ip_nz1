"""Label-free, aggregate-only probability-mass diagnostics."""
import argparse
import hashlib
import json
from pathlib import Path
from check_expanded_vlm_canary import validate


def summarize(receipt, rows, expected_count):
    validation = validate(receipt, rows, expected_count)
    ordered = sorted(row['yes_no_mass'] for row in rows)
    return {'model': receipt['model'], 'revision': receipt['revision'],
            'validation': validation, 'human_labels_read': False,
            'diagnostic_thresholds_not_selection_rules': True,
            'counts': {str(threshold): sum(value < threshold for value in ordered)
                       for threshold in (.1, .5, .9)},
            'median_mass': (ordered[len(ordered)//2-1]+ordered[len(ordered)//2])/2,
            'scores_modified': False, 'rows_excluded': 0}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--expected-count', type=int, choices=(4,400,2600), required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    receipt = json.loads((args.run/'receipt.json').read_text(encoding='utf-8'))
    path = args.run/'scores.jsonl'
    rows = [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]
    result = summarize(receipt,rows,args.expected_count)
    result['scores_sha256'] = hashlib.sha256(path.read_bytes()).hexdigest()
    with args.output.open('x',encoding='utf-8') as handle: json.dump(result,handle,indent=2)
    print(json.dumps(result,indent=2))


if __name__ == '__main__': main()
