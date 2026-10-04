"""Hash the pinned, downloaded inference-package subset without executing it."""
import argparse
import ast
import hashlib
import json
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    package=args.source/'sensenova_u1'
    files=sorted(package.rglob('*.py'))
    if len(files)!=12:raise ValueError('expected audited 12-file inference subset')
    hashes={}
    for file in files:
        ast.parse(file.read_text(encoding='utf-8'))
        hashes[file.relative_to(args.source).as_posix()]=hashlib.sha256(file.read_bytes()).hexdigest()
    artifact=dict(upstream_repository='https://github.com/OpenSenseNova/SenseNova-U1',
        upstream_commit='48bf8275478f2216d2e846f48bf7627bf56b1301',
        model='sensenova/SenseNova-U1.5-8B-MoT',revision='9feeeab8a2792514d109cd34589342a2cc1d4ab2',
        files_sha256=hashes,subset_only=True,source_executed=False,
        security_certified=False,weights_downloaded=False)
    with args.output.open('x',encoding='utf-8') as handle:json.dump(artifact,handle,indent=2)
    print(json.dumps(dict(files=len(hashes),source_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))


if __name__=='__main__':main()
