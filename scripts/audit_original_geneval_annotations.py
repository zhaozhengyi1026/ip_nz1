"""Read-only audit of public 2023 annotations; never infer 2025 study labels."""
import argparse
from collections import Counter
import csv
import hashlib
import json
from itertools import combinations
from pathlib import Path
import re
from urllib.parse import urlparse
import urllib.request


def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def reconstruct_known_splits(columns, records):
    """Explicit opt-in for observed 17+6 unquoted object-answer newlines.

    Reconstruct only this narrow schema-checked shape, preserving the literal
    newline in the object answer. Do not edit the CSV or invent any label value.
    """
    if len(columns) != 22 or columns[16] != 'Answer.task-objects':
        raise ValueError('split repair schema mismatch')
    repaired, changes = [], []
    i = 0
    while i < len(records):
        row = records[i]
        if len(row) == 22:
            repaired.append(row)
            i += 1
            continue
        if (len(row) == 17 and i+1 < len(records) and len(records[i+1]) == 6
                and re.match(r'^1\.', row[-1]) and re.match(r'^2\.', records[i+1][0])):
            merged = row[:16]+[row[16]+'\n'+records[i+1][0]]+records[i+1][1:]
            if len(merged) != 22 or merged[19] not in {'1', '2', '3', '4'}:
                raise ValueError('reconstructed row does not satisfy schema/scale')
            repaired.append(merged)
            changes.append({'source_record_numbers_1based': [i+1, i+2], 'column': columns[16],
                            'rule': 'join_literal_unquoted_newline_17_plus_6'})
            i += 2
        else:
            raise ValueError('unrecognized malformed record; refusing automatic repair')
    return repaired, changes


def audit_prompt_pairing(root: Path, repair_known_splits=False):
    """Audit source prompt sets without aggregating or recoding human ratings."""
    sources = {}
    hashes = {}
    for path in sorted((root/'annotations').glob('annotations_*.csv')):
        hashes[path.name] = checksum(path)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream)
            columns = next(reader)
            records = list(reader)
        if repair_known_splits:
            records, _ = reconstruct_known_splits(columns, records)
        if not {'Input.prompt_id', 'Input.image_id', 'Input.image_url', 'Input.caption'}.issubset(columns):
            raise ValueError('pairing schema mismatch')
        if any(len(r) != len(columns) for r in records):
            raise ValueError('malformed rows require an explicit validated reconstruction')
        prompts, images = {}, {}
        for values in records:
            row = dict(zip(columns, values))
            prompt = row['Input.prompt_id']
            if not prompt.isdigit() or not row['Input.image_id'] or not row['Input.image_url'] or not row['Input.caption']:
                raise ValueError('missing or invalid pairing identity')
            prompts.setdefault(prompt, set()).add(row['Input.caption'])
            images.setdefault((prompt, row['Input.image_id']), set()).add(row['Input.image_url'])
        sources[path.name] = {'prompts': prompts, 'images': images}
        if checksum(path) != hashes[path.name]:
            raise ValueError('source changed during pairing audit')
    if len(sources) < 2:
        raise ValueError('at least two annotation sources required')
    pairs = []
    for left, right in combinations(sources, 2):
        a, b = sources[left]['prompts'], sources[right]['prompts']
        common = set(a) & set(b)
        mismatch = sorted((key for key in common if a[key] != b[key] or len(a[key]) != 1), key=int)
        pairs.append({'left': left, 'right': right, 'intersection_prompt_count': len(common),
                      'left_only_prompt_ids': sorted(set(a)-set(b), key=int),
                      'right_only_prompt_ids': sorted(set(b)-set(a), key=int),
                      'caption_mismatch_prompt_ids': mismatch,
                      'identical_prompt_pool': set(a) == set(b) and not mismatch})
    all_sets = [set(s['prompts']) for s in sources.values()]
    shared = set.intersection(*all_sets)
    source_summaries = {}
    for name, source in sources.items():
        counts = Counter(prompt for prompt, _ in source['images'])
        source_summaries[name] = {'sha256': hashes[name], 'prompts': len(source['prompts']),
            'prompt_image_pairs': len(source['images']),
            'images_per_prompt_distribution': dict(sorted(Counter(counts.values()).items())),
            'prompt_ids_with_conflicting_captions': sorted((p for p,v in source['prompts'].items() if len(v)!=1), key=int),
            'image_identity_conflict_count': sum(len(urls)!=1 for urls in source['images'].values())}
    return {'kind': 'historical_prompt_pool_pairing_not_score_or_drift_reproduction',
            'common_prompt_ids': sorted(shared, key=int), 'common_prompt_count': len(shared),
            'union_prompt_count': len(set.union(*all_sets)), 'by_source': source_summaries,
            'pairwise': pairs, 'all_prompt_pools_identical': all(p['identical_prompt_pool'] for p in pairs),
            'note': 'Matching prompt IDs/captions does not pair pixels, seeds, human workers, or measurement scales.'}


def audit(root: Path, repair_known_splits=False):
    prompt_file = root/'prompts/evaluation_metadata.jsonl'
    prompts = [json.loads(line) for line in prompt_file.read_text(encoding='utf-8').splitlines() if line.strip()]
    summaries = {}
    for path in sorted((root/'annotations').glob('annotations_*.csv')):
        before = checksum(path)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.DictReader(stream)
            columns = reader.fieldnames
            rows = list(reader)
        with path.open(encoding='utf-8-sig', newline='') as stream:
            raw = csv.reader(stream)
            next(raw)
            raw_rows = list(raw)
            widths = [len(row) for row in raw_rows]
        repairs = []
        if repair_known_splits:
            canonical, repairs = reconstruct_known_splits(columns, raw_rows)
            rows = [dict(zip(columns, row)) for row in canonical]
        required = {'Input.prompt_id', 'Input.image_id', 'Input.image_url', 'Input.caption', 'Answer.task-quality'}
        if not required.issubset(columns):
            raise ValueError('unexpected annotation schema')
        images = Counter(row['Input.image_url'] for row in rows if row['Input.image_url'])
        ids = {(row['Input.prompt_id'], row['Input.image_id']) for row in rows}
        id_captions = {}
        alignment = Counter()
        for row in rows:
            key = row['Input.prompt_id']
            id_captions.setdefault(key, set()).add(row['Input.caption'])
        for key, captions in id_captions.items():
            try:
                index = int(key)
            except (ValueError, TypeError):
                alignment['non_integer_prompt_id'] += 1
                continue
            if not 0 <= index < len(prompts):
                alignment['out_of_range_prompt_id'] += 1
            elif captions == {prompts[index]['prompt']}:
                alignment['exact_caption_match_at_zero_based_id'] += 1
            else:
                alignment['caption_mismatch_at_zero_based_id'] += 1
        # Only schema/coverage/scale summaries. No fabricated binarization or image labels.
        summaries[path.name] = {
            'sha256': before, 'rows_are_annotation_responses_not_images': True,
            'response_rows': len(rows), 'unique_image_urls': len(images), 'unique_prompt_image_ids': len(ids),
            'raw_parsed_record_count': len(raw_rows), 'derived_reconstruction_applied': bool(repairs), 'reconstruction_log': repairs,
            'parsed_row_width_counts': dict(sorted(Counter(widths).items())),
            'malformed_record_numbers_1based_excluding_header': [i+1 for i, n in enumerate(widths) if n != len(columns)],
            'rows_with_missing_image_url': sum(not row['Input.image_url'] for row in rows),
            'unique_prompt_ids': len(id_captions), 'columns': columns,
            'responses_per_image_distribution': dict(sorted(Counter(images.values()).items())),
            'quality_response_values': [{'value': value, 'count': count} for value, count in
                                        sorted(Counter(row['Answer.task-quality'] for row in rows).items(), key=lambda x: repr(x[0]))],
            'missing_fields_by_column': {name: sum(row.get(name) is None for row in rows) for name in columns},
            'blank_answer_cells_by_column': {name: sum(not (row.get(name) or '').strip() for row in rows)
                                            for name in columns if name.startswith('Answer.')},
            'image_url_hosts': dict(Counter(urlparse(url).hostname for url in images)),
            'prompt_join_check': dict(alignment),
            'annotated_prompt_categories': dict(Counter(prompts[int(key)]['tag'] for key in id_captions
                                                       if key is not None and key.isdigit() and 0 <= int(key) < len(prompts))),
        }
        if before != checksum(path):
            raise ValueError('source changed during read-only audit')
    return {'kind': 'historical_2023_annotation_schema_audit_not_2025_drift_reproduction',
            'prompt_file_sha256': checksum(prompt_file), 'official_prompt_count': len(prompts),
            'prompt_categories': dict(Counter(row['tag'] for row in prompts)), 'annotation_files': summaries,
            'cross_source_prompt_pairing': audit_prompt_pairing(root, repair_known_splits)}


def check_image_index(root: Path, revision: str, metadata_output: Path):
    if not re.fullmatch('[0-9a-f]{40}', revision):
        raise ValueError('immutable dataset revision required')
    url = f'https://huggingface.co/api/datasets/djghosh/aigen-images/revision/{revision}?blobs=true'
    with urllib.request.urlopen(url, timeout=60) as response:
        metadata = json.load(response)
    if metadata['sha'] != revision:
        raise ValueError('image dataset revision mismatch')
    with metadata_output.open('x', encoding='utf-8') as stream:
        json.dump(metadata, stream, indent=2)
    indexed = {row['rfilename'] for row in metadata['siblings']}
    summaries = {}
    for path in sorted((root/'annotations').glob('annotations_*.csv')):
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream)
            columns = next(reader)
            records, repairs = reconstruct_known_splits(columns, list(reader))
        urls = {row[columns.index('Input.image_url')] for row in records}
        found = missing = unexpected = 0
        for image_url in urls:
            parsed = urlparse(image_url)
            prefix = '/datasets/djghosh/aigen-images/resolve/'
            if parsed.hostname != 'huggingface.co' or not parsed.path.startswith(prefix):
                unexpected += 1
                continue
            relative = parsed.path[len(prefix):].split('/', 1)[1]
            if relative in indexed:
                found += 1
            else:
                missing += 1
        summaries[path.name] = {'unique_image_urls': len(urls), 'found_in_immutable_index': found,
                                'missing_from_index': missing, 'unexpected_url_source': unexpected}
    return {'dataset': metadata['id'], 'revision': revision, 'indexed_files': len(indexed),
            'license_field': metadata.get('cardData', {}).get('license'),
            'metadata_sha256': checksum(metadata_output), 'images_downloaded': 0,
            'scope': 'file_index_membership_not_pixel_or_label_verification', 'by_source': summaries}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path('external/GenEval-original-20261019'))
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--repair-known-splits', action='store_true', help='explicitly reconstruct narrowly verified unquoted-newline cases in memory only')
    parser.add_argument('--check-dataset-revision', help='optional immutable public image index audit; does not download images')
    args = parser.parse_args()
    result = audit(args.root, args.repair_known_splits)
    if args.check_dataset_revision:
        result['historical_image_index'] = check_image_index(args.root, args.check_dataset_revision,
                                                           args.output.with_name('aigen-images-metadata.json'))
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps({name: {'responses': row['response_rows'], 'images': row['unique_image_urls'],
                            'prompts': row['unique_prompt_ids'], 'reconstructed_responses': len(row['reconstruction_log']),
                            'missing_quality_fields': row['missing_fields_by_column']['Answer.task-quality']}
                      for name, row in result['annotation_files'].items()}, ensure_ascii=False))
