"""Snapshot completed downloader log entries and verify bytes before rsync."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re
try:
    from .validate_image_manifest import safe_path
except ImportError:
    from validate_image_manifest import safe_path


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--image-root',type=Path,required=True)
    parser.add_argument('--log',type=Path,required=True)
    parser.add_argument('--output-prefix',type=Path,required=True)
    parser.add_argument('--exclude-files-from',type=Path,action='append',default=[])
    args=parser.parse_args()
    outputs=[Path(str(args.output_prefix)+suffix) for suffix in ('.files.txt','.receipt.json')]
    if any(p.exists() for p in outputs):
        raise FileExistsError('use a new snapshot prefix')
    with args.manifest.open(encoding='utf-8',newline='') as handle:
        rows=list(csv.DictReader(handle))
    paths={r['img_path']:r for r in rows}
    if len(paths)!=len(rows):
        raise ValueError('duplicate image paths')
    completed={}
    excluded = set()
    for path in args.exclude_files_from:
        excluded.update(path.read_text(encoding='utf-8').splitlines())
    if excluded - set(paths):
        raise ValueError('excluded paths absent from frozen manifest')
    for line in args.log.read_text(encoding='utf-8',errors='strict').splitlines():
        match=re.fullmatch(r'(?:downloaded|reused_verified) (.+): (\d+) bytes, sha256=([a-f0-9]{64})',line)
        if match:
            relative,size,sha=match.groups()
            if relative not in paths:
                raise ValueError('log image absent from frozen manifest')
            completed[relative]=(int(size),sha)
    files=[]
    for relative,(size,sha) in sorted(completed.items()):
        if relative in excluded:
            continue
        payload=safe_path(args.image_root,relative).read_bytes()
        if len(payload)!=size or hashlib.sha256(payload).hexdigest()!=sha:
            raise ValueError('completed image byte mismatch: '+relative)
        files.append(dict(img_path=relative,bytes=size,sha256=sha,sample_id=paths[relative]['sample_id']))
    if not files:
        raise ValueError('no completed images')
    outputs[0].parent.mkdir(parents=True,exist_ok=True)
    with outputs[0].open('x',encoding='utf-8',newline='\n') as handle:
        handle.write('\n'.join(r['img_path'] for r in files)+'\n')
    with outputs[1].open('x',encoding='utf-8') as handle:
        json.dump(dict(human_labels_read=False,manifest_sha256=hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
            completed_files=len(files),files=files,limitation='Completed log/byte snapshot only; final full CRC/decode validation still required.'),handle,indent=2)
    print(json.dumps(dict(completed_files=len(files),payload_bytes=sum(r['bytes'] for r in files))))


if __name__=='__main__':
    main()
