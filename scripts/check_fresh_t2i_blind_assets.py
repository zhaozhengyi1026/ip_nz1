"""Check shared review file allowlist and exact image provenance without labels."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def validate(folder, panel):
    with (folder / 'images.csv').open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ['image_id', 'prompt_id', 'prompt', 'image_file', 'image_sha256']:
            raise ValueError('unexpected public fields; possible identity leakage')
        rows = list(reader)
    expected_ids = {f'r{i:03d}' for i in range(1, 49)}
    if len(rows) != 48 or {r['image_id'] for r in rows} != expected_ids:
        raise ValueError('image identity grid mismatch')
    prompts = {p['prompt_id']: p['prompt'] for p in panel['prompts']}
    counts = dict.fromkeys(prompts, 0)
    allowed = {'images.csv', 'README.txt'}
    for row in rows:
        name = 'images/' + row['image_id'] + '.png'
        if row['image_file'] != name or row['prompt'] != prompts[row['prompt_id']]:
            raise ValueError('filename or literal prompt mismatch')
        if hashlib.sha256((folder / name).read_bytes()).hexdigest() != row['image_sha256']:
            raise ValueError('image provenance mismatch')
        counts[row['prompt_id']] += 1
        allowed.add(name)
    if any(count != 4 for count in counts.values()):
        raise ValueError('paired prompt coverage mismatch')
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
    if actual != allowed:
        raise ValueError('unexpected or missing shared files; inspect before sharing')
    return dict(images=48, prompt_groups=12, public_fields_checked=True,
                shared_file_allowlist_checked=True, stylistic_model_inference_prevented=False,
                annotation_ui_ready=False, human_labels_read=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--panel', type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(validate(args.review, json.loads(args.panel.read_text(encoding='utf-8'))), indent=2))


if __name__ == '__main__': main()
