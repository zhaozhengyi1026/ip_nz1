"""Validate the exact resource/template source freeze, without reading labels."""
import argparse
import hashlib
import json
from pathlib import Path
try:
    from .freeze_resource_template_runtime import FILES
except ImportError:
    from freeze_resource_template_runtime import FILES


def verify(receipt, root):
    if receipt.get('analysis_status') != 'exploratory_post_reveal_resource_template' or receipt.get('human_labels_read') is not False:
        raise ValueError('invalid freeze status')
    if set(receipt['files']) != set(FILES):
        raise ValueError('incomplete runtime source set')
    revisions = {'Qwen/Qwen3-VL-8B-Instruct': '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',
                 'google/gemma-3-12b-it': '96b6f1eccf38110c56df3a15bffe176da04bfd80'}
    if receipt.get('model_revisions') != revisions:
        raise ValueError('unexpected model revisions')
    normalized = []
    for name, expected in receipt['files'].items():
        data = (root / name).read_bytes()
        if hashlib.sha256(data).hexdigest() == expected:
            continue
        if hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest() != expected:
            raise ValueError(f'content mismatch: {name}')
        normalized.append(name)
    return {'valid': True, 'files_verified': len(FILES),
            'newline_equivalent_files': normalized, 'human_labels_read': False}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.receipt.read_text(encoding='utf-8')),
                            Path(__file__).resolve().parents[1])))


if __name__ == '__main__':
    main()
