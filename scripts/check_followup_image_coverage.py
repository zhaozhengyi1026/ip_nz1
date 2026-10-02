"""Lightweight existence preflight only; not image-content validation."""
import argparse
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--image-root',type=Path,action='append',required=True)
    args = parser.parse_args()
    with args.manifest.open(encoding='utf-8',newline='') as handle:
        rows = list(csv.DictReader(handle))
    existing = 0
    for row in rows:
        relative = PurePosixPath(row['img_path'].replace('\\','/'))
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('unsafe image path')
        existing += any(root.joinpath(*relative.parts).is_file() for root in args.image_root)
    print(json.dumps(dict(rows=len(rows),existing=existing,missing=len(rows)-existing,
        manifest_sha256=hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        human_labels_read=False,decoded_or_hashed_images=False)))


if __name__=='__main__':
    main()
