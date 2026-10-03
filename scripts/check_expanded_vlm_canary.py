"""Validate canary completeness and binary probability arithmetic, CPU only."""
import argparse
import json
import math
from pathlib import Path


def validate(receipt, rows, expected_count=4):
    expected = receipt['sample_ids']
    if expected_count not in (4, 400, 2600):
        raise ValueError('unsupported development run size')
    if len(expected) != expected_count or len(set(expected)) != expected_count:
        raise ValueError('unexpected development ID count')
    if receipt.get('human_labels_read') is not False:
        raise ValueError('label access receipt invalid')
    actual = [r['sample_id'] for r in rows]
    if len(actual) != len(set(actual)) or set(actual) != set(expected):
        raise ValueError('missing, duplicate or unexpected observations')
    for row in rows:
        yes, no, mass, normalized = [row[k] for k in
            ('yes_probability', 'no_probability', 'yes_no_mass', 'normalized_yes')]
        if not all(math.isfinite(v) and 0 <= v <= 1 + 1e-6 for v in (yes, no, mass, normalized)):
            raise ValueError('invalid probability')
        if mass <= 0 or not math.isclose(mass, yes + no, rel_tol=1e-6, abs_tol=1e-8):
            raise ValueError('binary mass mismatch')
        if not math.isclose(normalized, yes / mass, rel_tol=1e-6, abs_tol=1e-8):
            raise ValueError('normalization mismatch')
        if row['answer'].strip().lower() not in ('yes', 'no'):
            raise ValueError('answer is not strictly Yes/No; inspect reasoning/template')
        if not math.isfinite(row['inference_seconds']) or row['inference_seconds'] <= 0:
            raise ValueError('invalid inference timing')
    return {'complete_observations': len(rows),
            'minimum_yes_no_mass': min(r['yes_no_mass'] for r in rows),
            'maximum_yes_no_mass': max(r['yes_no_mass'] for r in rows),
            'numerical_and_format_checks_pass': True,
            'semantic_accuracy_certified': False,
            'scoring_mass_threshold_certified': False}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run', type=Path)
    parser.add_argument('--expected-count', type=int, choices=(4, 400, 2600), default=4)
    args = parser.parse_args()
    receipt = json.loads((args.run / 'receipt.json').read_text(encoding='utf-8'))
    rows = [json.loads(line) for line in (args.run / 'scores.jsonl').read_text(encoding='utf-8').splitlines()]
    print(json.dumps(validate(receipt, rows, args.expected_count), indent=2))


if __name__ == '__main__':
    main()
