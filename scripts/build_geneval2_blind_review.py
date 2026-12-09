"""Build a metadata-stripped, bilingual offline review package after full generation.

Does not read machine scores or infer human labels. Private identities never enter
the distributable directory. Production requires independently verified full grids.
"""
from __future__ import annotations

import argparse
import base64
from datetime import datetime, timezone
import hashlib
import io
import json
from pathlib import Path
import secrets

try:
    from .run_geneval2_scores import file_hash
    from .verify_geneval2_generation import verify
except ImportError:
    from run_geneval2_scores import file_hash
    from verify_geneval2_generation import verify


def json_bytes(value):
    return (json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf-8')


def translations_for(panel, path):
    document = json.loads(path.read_text(encoding='utf-8'))
    if document.get('schema_version') != 1:
        raise ValueError('unsupported translation schema')
    # Bind original input file separately in collect(); here bind exact English text.
    rows = document['items']
    by_id = {r['prompt_id']: r for r in rows}
    if len(by_id) != len(rows) or set(by_id) != {r['prompt_id'] for r in panel}:
        raise ValueError('translations must cover exactly the panel, without duplicate IDs')
    for row in panel:
        translated = by_id[row['prompt_id']]
        if translated['prompt_en'] != row['prompt'] or not translated['prompt_zh'].strip():
            raise ValueError('translation English prompt mismatch or missing Chinese prompt')
        if len(translated['questions']) != len(row['vqa_list']):
            raise ValueError('translation question count mismatch')
        for (question, answer), entry in zip(row['vqa_list'], translated['questions']):
            if (entry['question_en'] != question or entry['expected_en'] != answer
                    or not entry['question_zh'].strip() or not entry['expected_zh'].strip()):
                raise ValueError('translation question/target mismatch or missing Chinese text')
    return by_id


def collect(panel_path, freeze_path, runs, source, helper):
    panel = json.loads(panel_path.read_text(encoding='utf-8'))
    rows = []
    if set(runs) != {'sdxl', 'qwen_image'}:
        raise ValueError('this frozen pilot requires both sdxl and qwen_image')
    for key, run in runs.items():
        gate = verify(run, panel_path, freeze_path, key, source, helper)
        if not gate['complete']:
            raise ValueError('full generation required; canary/partial grids are not review pools')
        config = json.loads((run/'run.json').read_text(encoding='utf-8'))['config']
        by_id = {t['prompt_id']: t for t in config['tasks']}
        for prompt in panel:
            task = by_id[prompt['prompt_id']]
            record = json.loads((run/'samples'/task['sample_id']/'record.json').read_text(encoding='utf-8'))
            rows.append({**task, 'image_sha256': record['image_sha256'],
                         'image_path': run/'samples'/task['sample_id']/'image.png', 'panel_row': prompt})
    return panel, rows


def prepare_payload(rows, translated, panel_sha256, data_origin='human_review'):
    """Pure package preparation: fresh opaque IDs, random order, stripped PNGs."""
    from PIL import Image
    if data_origin not in {'human_review', 'synthetic_test'} or not rows:
        raise ValueError('nonempty pool and known origin required')
    sample_ids, pairs, identities, items = set(), set(), [], []
    for row in rows:
        if row['sample_id'] in sample_ids or (row['prompt_id'], row['generator']) in pairs:
            raise ValueError('duplicate sample or prompt/generator')
        sample_ids.add(row['sample_id'])
        pairs.add((row['prompt_id'], row['generator']))
        if file_hash(row['image_path']) != row['image_sha256']:
            raise ValueError('source image checksum mismatch')
        with Image.open(row['image_path']) as original:
            if original.format != 'PNG':
                raise ValueError('PNG required')
            original.load()
            # New image object deliberately has no EXIF/text/model metadata.
            clean = Image.frombytes(original.mode, original.size, original.tobytes())
            if original.mode == 'P':
                clean.putpalette(original.getpalette())
                raise ValueError('palette images require an explicit transparency protocol')
            stream = io.BytesIO()
            clean.save(stream, format='PNG')
            public_png = stream.getvalue()
        item_id = 'item-'+secrets.token_hex(12)
        identities.append({k: row[k] for k in ('sample_id', 'prompt_id', 'image_sha256')} | {'item_id': item_id})
        text = translated[row['prompt_id']]
        items.append({'item_id': item_id, 'image_sha256': row['image_sha256'],
                      'display_image_sha256': hashlib.sha256(public_png).hexdigest(),
                      'image': 'data:image/png;base64,'+base64.b64encode(public_png).decode(),
                      'prompt_en': text['prompt_en'], 'prompt_zh': text['prompt_zh'],
                      'conditions': [{k: q[k] for k in ('question_en', 'question_zh', 'expected_en', 'expected_zh')}
                                     for q in text['questions']]})
    secrets.SystemRandom().shuffle(items)
    identity = {'schema_version': 1, 'panel_sha256': panel_sha256, 'items': identities}
    identity_content = json_bytes(identity)
    payload = {'schema_version': 1, 'data_origin': data_origin,
               'review_set_sha256': hashlib.sha256(identity_content).hexdigest(), 'items': items}
    return identity_content, payload


def build(panel_path, freeze_path, runs, source, helper, translations_path, output, private_identity):
    if output.exists() or private_identity.exists():
        raise FileExistsError('new output and identity paths required; no overwrite')
    if not output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('new distributable output must be under project Temp')
    if private_identity.resolve().is_relative_to(output.resolve()):
        raise ValueError('private identity must be outside distributable output')
    private_root = Path('data/human_reviews').resolve()
    if not private_identity.resolve().is_relative_to(private_root):
        raise ValueError('new private identity must be under data/human_reviews')
    panel, rows = collect(panel_path, freeze_path, runs, source, helper)
    translation_document = json.loads(translations_path.read_text(encoding='utf-8'))
    if translation_document.get('panel_sha256') != file_hash(panel_path):
        raise ValueError('translation panel fingerprint mismatch')
    translated = translations_for(panel, translations_path)
    identity, payload = prepare_payload(rows, translated, file_hash(panel_path))
    # Keep the HTML small; opaque asset filenames do not reveal model/prompt IDs.
    assets = {}
    for item in payload['items']:
        name = item['item_id']+'.png'
        assets[name] = base64.b64decode(item['image'].split(',', 1)[1])
        item['image'] = 'images/'+name
    template = Path(__file__).with_name('templates')/'geneval2_review.html'
    # Escape script-closing text and all '<' in arbitrary input, never interpolate HTML.
    embedded = json.dumps(payload, ensure_ascii=False, allow_nan=False).replace('<', '\\u003c')
    html = template.read_text(encoding='utf-8').replace('/*__REVIEW_DATA__*/null', embedded)
    if html == template.read_text(encoding='utf-8'):
        raise ValueError('review template data marker missing')
    output.mkdir(parents=True, exist_ok=False)
    (output/'images').mkdir()
    for name, content in assets.items():
        with (output/'images'/name).open('xb') as stream:
            stream.write(content)
    private_identity.parent.mkdir(parents=True, exist_ok=True)
    with private_identity.open('xb') as stream:
        stream.write(identity)
    with (output/'index.html').open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(html)
    receipt = {'schema_version': 1, 'scope': 'review_package_not_human_results',
               'created_utc': datetime.now(timezone.utc).isoformat(), 'images': len(rows),
               'panel_sha256': file_hash(panel_path), 'translations_sha256': file_hash(translations_path),
               'identity_sha256': file_hash(private_identity), 'html_sha256': file_hash(output/'index.html'),
               'builder_sha256': file_hash(Path(__file__)), 'template_sha256': file_hash(template),
               'source_sha256': file_hash(source), 'helper_sha256': file_hash(helper),
               'note': 'Private identity is not distributed. Original image hashes bind identical displayed pixels; PNG metadata stripped.'}
    with (output/'package-receipt.json').open('xb') as stream:
        stream.write(json_bytes(receipt))
    return receipt


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('panel', 'freeze', 'sdxl', 'qwen-image', 'source', 'helper', 'translations', 'output', 'private-identity'):
        parser.add_argument('--'+name, type=Path, required=True)
    args = parser.parse_args()
    print(json.dumps(build(args.panel, args.freeze, {'sdxl': args.sdxl, 'qwen_image': args.qwen_image},
                           args.source, args.helper, args.translations, args.output, args.private_identity), ensure_ascii=False))


if __name__ == '__main__':
    main()
