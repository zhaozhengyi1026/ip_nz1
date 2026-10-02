"""Verify question-production hashes without labels or mutable job guesses."""
import argparse
import hashlib
import json
from pathlib import Path
try:
    from .freeze_question_generation_runtime import FILES
except ImportError:
    from freeze_question_generation_runtime import FILES


def verify(receipt, root):
    if receipt.get('analysis_status') != 'exploratory_post_reveal_question_generation' or receipt.get('human_labels_read') is not False:
        raise ValueError('invalid runtime status')
    if set(receipt['files']) != set(FILES):
        raise ValueError('incomplete source set')
    if (receipt.get('model_id'), receipt.get('revision')) != ('Qwen/Qwen3-VL-8B-Instruct', '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'):
        raise ValueError('unexpected model revision')
    normalized = []
    for name, expected in receipt['files'].items():
        data = (root/name).read_bytes()
        if hashlib.sha256(data).hexdigest() == expected:
            continue
        if hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest() != expected:
            raise ValueError(f'content mismatch: {name}')
        normalized.append(name)
    return dict(valid=True, files_verified=len(FILES), newline_equivalent_files=normalized,
                human_labels_read=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('receipt', type=Path)
    args = parser.parse_args()
    print(json.dumps(verify(json.loads(args.receipt.read_text(encoding='utf-8')),
                            Path(__file__).resolve().parents[1])))


if __name__ == '__main__':
    main()
