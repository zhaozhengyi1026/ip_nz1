"""Independent CPU verification of the pinned source subset, without imports."""
import argparse
import ast
import hashlib
import json
from pathlib import Path


def validate(source,freeze):
    if freeze['upstream_commit']!='48bf8275478f2216d2e846f48bf7627bf56b1301' or freeze['revision']!='9feeeab8a2792514d109cd34589342a2cc1d4ab2':
        raise ValueError('fixed source/model identity mismatch')
    if freeze.get('weights_downloaded') is not False or freeze.get('source_executed') is not False:
        raise ValueError('metadata-only source scope required')
    files=sorted((source/'sensenova_u1').rglob('*.py'))
    hashes={}
    for file in files:
        ast.parse(file.read_text(encoding='utf-8'))
        hashes[file.relative_to(source).as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    if len(hashes)!=12 or hashes!=freeze['files_sha256']:
        raise ValueError('missing, extra or changed source files')
    return dict(source_files=12,syntax_parsed=True,sha256_verified=True,
                source_executed=False,weights_downloaded=False,security_certified=False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    args=parser.parse_args()
    freeze=json.loads(Path('research/artifacts/sensenova_inference_source_2026-10-04.json').read_text(encoding='utf-8'))
    print(json.dumps(validate(args.source,freeze),indent=2))


if __name__=='__main__':main()
