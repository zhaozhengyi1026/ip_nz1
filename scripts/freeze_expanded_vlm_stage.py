"""Freeze new-model development calibrators and test inference sources."""
import argparse
import hashlib
import json
from pathlib import Path

SOURCES = ('scripts/run_expanded_vlm_canary.py', 'superpod/expanded_vlm_test.sbatch',
           'research/expanded_vlm_test_protocol_2026-10-03.md',
           'research/artifacts/evalmuse_test_2600_manifest.csv')


def digest(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--qwen', type=Path)
    parser.add_argument('--gemma', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--verify', type=Path)
    args = parser.parse_args()
    if args.verify:
        receipt = json.loads(args.verify.read_text(encoding='utf-8'))
        for path, expected in receipt['sources'].items():
            if digest(path) != expected: raise ValueError('source changed: '+path)
        print('expanded stage source hashes verified')
        return
    if not all((args.qwen, args.gemma, args.output)):
        parser.error('qwen, gemma and output required when freezing')
    models = {}
    for name, path, method in [('qwen38', args.qwen, 'logistic'), ('gemma4', args.gemma, 'isotonic')]:
        report = json.loads(path.read_text(encoding='utf-8'))
        if report['test_labels_read'] is not False or report['calibration']['rows'] != 400:
            raise ValueError('invalid development analysis')
        if report['calibration']['chosen_method'] != method:
            raise ValueError('unexpected frozen calibrator')
        models[name] = {'model': report['model'], 'revision': report['revision'],
                        'calibrator': report['fitted_model'], 'analysis_sha256': digest(path)}
    receipt = {'status': 'post_reveal_exploratory', 'original_target_unchanged': True,
               'models': models, 'sources': {p: digest(p) for p in SOURCES}}
    with args.output.open('x', encoding='utf-8') as handle: json.dump(receipt,handle,indent=2)
    print(json.dumps({'freeze_sha256': digest(args.output)}))


if __name__ == '__main__': main()
