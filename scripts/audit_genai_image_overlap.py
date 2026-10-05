"""Exact old-cohort/new-development image audit; no labels or image changes."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from PIL import Image


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def members(manifest, root):
    with manifest.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    for row in rows:
        relative = Path(row['img_path'])
        if relative.is_absolute() or '..' in relative.parts:
            raise ValueError('unsafe image path')
        path = root / relative
        with Image.open(path) as image:
            image.load()
            rgb = image.convert('RGB')
            pixels = hashlib.sha256(str(rgb.size).encode('ascii') + b'\0' + rgb.tobytes()).hexdigest()
        yield dict(sample_id=row['sample_id'], img_path=relative.as_posix(),
                   file_sha256=sha(path), rgb_sha256=pixels)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--new-manifest', type=Path, required=True)
    parser.add_argument('--new-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    old = []
    sources = {}
    for name, directory in (
        ('evalmuse_replacement_development_400_manifest.csv', 'evalmuse_replacement_400'),
        ('evalmuse_test_2600_manifest.csv', 'evalmuse_test_2600')):
        manifest = Path('research/artifacts') / name
        sources[name] = sha(manifest)
        for record in members(manifest, Path('data') / directory / 'images'):
            old.append({**record, 'cohort': directory})
        print(json.dumps(dict(old_images=len(old), cohort=directory)), flush=True)
    # Retain reusable hash index locally; absence of a final audit is not a pass.
    with (args.output / 'old-index.json').open('x') as handle:
        json.dump(old, handle)
    new = list(members(args.new_manifest, args.new_root))
    matches = {}
    for field in ('file_sha256', 'rgb_sha256'):
        indexed = {}
        for record in old:
            indexed.setdefault(record[field], []).append(record)
        matches[field] = [dict(new=record, old=indexed[record[field]])
                          for record in new if record[field] in indexed]
    receipt = dict(old_images=len(old), new_images=len(new), matches=matches,
                   old_manifest_sha256=sources, new_manifest_sha256=sha(args.new_manifest),
                   implementation_sha256=sha(Path(__file__)), human_labels_read=False,
                   limitation='Exact bytes and decoded RGB only; not semantic/perceptual independence or training exposure.')
    with (args.output / 'receipt.json').open('x') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(dict(old_images=len(old), new_images=len(new),
                          matches={key: len(value) for key, value in matches.items()})), flush=True)


if __name__ == '__main__':
    main()
