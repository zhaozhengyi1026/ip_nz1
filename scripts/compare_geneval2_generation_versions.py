"""Require exact AST equality of image-producing logic across metadata-only edits."""
import argparse
import ast
import hashlib
import json
from pathlib import Path

NAMES = {'Generator', 'prepare', 'commit_image'}


def compare(old_source: Path, new_source: Path):
    snapshots = []
    for path in (old_source, new_source):
        tree = ast.parse(path.read_text(encoding='utf-8'))
        nodes = {node.name: ast.dump(node, include_attributes=False) for node in tree.body
                 if isinstance(node, (ast.ClassDef, ast.FunctionDef)) and node.name in NAMES}
        if set(nodes) != NAMES:
            raise ValueError('generation code elements missing')
        snapshots.append(nodes)
    return {'scope': 'image_generation_class_task_seeds_and_atomic_image_commit_only',
            'generation_math_unchanged': snapshots[0] == snapshots[1],
            'old_source_sha256': hashlib.sha256(old_source.read_bytes()).hexdigest(),
            'new_source_sha256': hashlib.sha256(new_source.read_bytes()).hexdigest(),
            'compared_elements': sorted(NAMES)}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--old', type=Path, required=True)
    parser.add_argument('--new', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    result = compare(args.old, args.new)
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, indent=2)
        stream.write('\n')
    if not result['generation_math_unchanged']:
        raise ValueError('generation logic changed; prior canary cannot establish compatibility')
    print(json.dumps(result))
