"""Check shared review file allowlist and exact image provenance without labels."""
import argparse
import csv
import hashlib
import json
import re
from pathlib import Path


def validate(folder, panel, rubric=None):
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
    html_path = folder / 'index.html'
    if html_path.exists():
        if rubric is None: raise ValueError('HTML requires independent rubric comparison')
        document = html_path.read_text(encoding='utf-8')
        match = re.search(r'const DATA=(.*),KEY=DATA.dataset', document)
        if not match: raise ValueError('missing public UI payload')
        payload = json.loads(match.group(1))
        if set(payload) != {'dataset','rubric_sha256','cases'} or payload['dataset'] != 'fresh-t2i-48-20261004':
            raise ValueError('unexpected UI payload fields')
        if payload['rubric_sha256'] != 'b199b6b9681b9e46f9961ee710be29570cab8dbd09808353d97032bbabd6d3db':
            raise ValueError('UI fixed rubric identity mismatch')
        by_prompt = {p['prompt_id']: p for p in rubric['prompts']}
        if len(payload['cases']) != 48: raise ValueError('UI grid mismatch')
        for case,row in zip(payload['cases'],rows):
            if set(case) != {'image_id','prompt','prompt_zh','image_file','criteria'}:
                raise ValueError('unexpected UI case fields')
            p = by_prompt[row['prompt_id']]
            if any(case[k] != row[k] for k in ('image_id','prompt','image_file')) or case['prompt_zh'] != p['prompt_zh']:
                raise ValueError('UI public identity mismatch')
            if len(case['criteria']) != len(p['criteria']): raise ValueError('UI criterion count mismatch')
            for actual,frozen in zip(case['criteria'],p['criteria']):
                if set(actual) != {'criterion_id','text_zh','text_en'} or any(actual[k] != frozen[k] for k in frozen):
                    raise ValueError('UI rubric changed or private fields embedded')
                if not isinstance(actual['text_en'],str) or not actual['text_en'].strip():
                    raise ValueError('missing English criterion translation')
        if re.search(r'Qwen|Gemma|FLUX|Ming-Image|PRIVATE_identity_map|https?://',document,re.I):
            raise ValueError('identity or external network reference in HTML')
        allowed.add('index.html')
    actual = {p.relative_to(folder).as_posix() for p in folder.rglob('*') if p.is_file()}
    if actual != allowed:
        raise ValueError('unexpected or missing shared files; inspect before sharing')
    return dict(images=48, prompt_groups=12, public_fields_checked=True,
                shared_file_allowlist_checked=True, stylistic_model_inference_prevented=False,
                annotation_ui_ready=False, html_payload_checked=html_path.exists(),
                human_labels_read=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--panel', type=Path, required=True)
    args = parser.parse_args()
    rubric_path = Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json')
    rubric = json.loads(rubric_path.read_text(encoding='utf-8')) if (args.review/'index.html').exists() else None
    print(json.dumps(validate(args.review, json.loads(args.panel.read_text(encoding='utf-8')),rubric), indent=2))


if __name__ == '__main__': main()
