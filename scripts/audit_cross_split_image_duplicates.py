"""Audit actual experiment images for byte-identical and decoded-RGB duplicates."""
import csv
import hashlib
import json
from pathlib import Path
from PIL import Image
from validate_image_manifest import safe_path

ROOT = Path(__file__).resolve().parents[1]


def main():
    output = ROOT / 'research/artifacts/cross_split_image_duplicate_audit.json'
    if output.exists():
        raise FileExistsError('refusing to overwrite prior audit')
    sources, by_bytes, by_pixels, counts = {}, {}, {}, {}
    for split, manifest_name, directory in (
        ('development', 'evalmuse_replacement_development_400_manifest.csv', 'evalmuse_replacement_400'),
        ('test', 'evalmuse_test_2600_manifest.csv', 'evalmuse_test_2600')):
        manifest_path = ROOT / 'research/artifacts' / manifest_name
        sources[manifest_name] = hashlib.sha256(manifest_path.read_bytes()).hexdigest()
        with manifest_path.open(encoding='utf-8', newline='') as handle:
            rows = list(csv.DictReader(handle))
        counts[split] = len(rows)
        for row in rows:
            path = safe_path(ROOT / 'data' / directory / 'images', row['img_path'])
            payload = path.read_bytes()
            byte_hash = hashlib.sha256(payload).hexdigest()
            with Image.open(path) as image:
                image.load()
                rgb = image.convert('RGB')
                pixel_hash = hashlib.sha256(str(rgb.size).encode('ascii') + b'\0' + rgb.tobytes()).hexdigest()
            metadata = dict(split=split, sample_id=row['sample_id'], img_path=row['img_path'])
            by_bytes.setdefault(byte_hash, []).append(metadata)
            by_pixels.setdefault(pixel_hash, []).append(metadata)
    duplicates = lambda indexed: [dict(sha256=digest, images=items) for digest, items in indexed.items() if len(items)>1]
    byte_groups, pixel_groups = duplicates(by_bytes), duplicates(by_pixels)
    cross = lambda groups: sum(len({r['split'] for r in g['images']})>1 for g in groups)
    receipt = dict(human_labels_read=False, split_modified=False, source_sha256=sources, image_counts=counts,
        byte_duplicate_groups=byte_groups, decoded_rgb_duplicate_groups=pixel_groups,
        cross_split_byte_duplicate_groups=cross(byte_groups), cross_split_decoded_rgb_duplicate_groups=cross(pixel_groups),
        limitation='Exact file/RGB equality only; not a perceptual near-duplicate or prompt-isolation guarantee.',
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with output.open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(dict(image_counts=counts, byte_duplicate_groups=len(byte_groups), decoded_rgb_duplicate_groups=len(pixel_groups),
                         cross_split_byte_duplicate_groups=cross(byte_groups), cross_split_decoded_rgb_duplicate_groups=cross(pixel_groups))))


if __name__ == '__main__':
    main()
