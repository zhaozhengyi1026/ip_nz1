"""Freeze a paired-prompt GenEval drift pilot, without quality-based selection.

Plans only: no downloads, image generation, scoring, binarization or human labels.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
from pathlib import Path

try:
    from .audit_original_geneval_annotations import audit_prompt_pairing, reconstruct_known_splits
    from .run_geneval2_scores import file_hash, publish
except ImportError:
    from audit_original_geneval_annotations import audit_prompt_pairing, reconstruct_known_splits
    from run_geneval2_scores import file_hash, publish

CATEGORIES = ('single_object', 'two_object', 'counting', 'colors', 'position', 'color_attr')
SOURCES = {'sdv2_historical': 'annotations_sdv2.csv', 'if_xl_historical': 'annotations_if-xl.csv'}


def choose(prompts, common_ids, per_category=4):
    if type(per_category) is not int or per_category < 1:
        raise ValueError('positive integer per-category sample count required')
    groups = defaultdict(list)
    if len(set(common_ids)) != len(common_ids):
        raise ValueError('duplicate common prompt IDs')
    for key in common_ids:
        if not key.isdigit() or not 0 <= int(key) < len(prompts):
            raise ValueError('invalid common prompt ID')
        row = prompts[int(key)]
        if row['tag'] not in CATEGORIES:
            raise ValueError('unknown category')
        rank = hashlib.sha256(('geneval-drift-pilot-v1|'+key+'|'+row['prompt']).encode()).hexdigest()
        groups[row['tag']].append((rank, key))
    selected = []
    for category in CATEGORIES:
        if len(groups[category]) < per_category:
            raise ValueError('insufficient paired prompts for category '+category)
        for within, (_, key) in enumerate(sorted(groups[category])[:per_category]):
            selected.append({'source_row_index_0based': int(key), 'prompt_id': 'ge1-'+key.zfill(5),
                'historical_prompt_id': key, 'prompt': prompts[int(key)]['prompt'], 'category': category,
                'bridge_subset': within == 0, 'metadata': prompts[int(key)], 'seed_for_new_generation': 6910+int(key)})
    return selected


def freeze(root, generator_freeze, repair_known_splits=False):
    pairing = audit_prompt_pairing(root, repair_known_splits)
    if not pairing['all_prompt_pools_identical']:
        raise ValueError('historical prompt pools not identical; revise protocol rather than silently intersect')
    if any(s['image_identity_conflict_count'] for s in pairing['by_source'].values()):
        raise ValueError('historical image identity conflict')
    prompt_file = root/'prompts/evaluation_metadata.jsonl'
    prompts = [json.loads(line) for line in prompt_file.read_text(encoding='utf-8').splitlines() if line.strip()]
    selected = choose(prompts, pairing['common_prompt_ids'])
    assets = []
    for source, filename in SOURCES.items():
        path = root/'annotations'/filename
        with path.open(encoding='utf-8-sig', newline='') as stream:
            reader = csv.reader(stream)
            columns = next(reader)
            records = list(reader)
        if repair_known_splits:
            records, _ = reconstruct_known_splits(columns, records)
        by_prompt = defaultdict(dict)
        for values in records:
            if len(values) != len(columns):
                raise ValueError('malformed annotation record')
            row = dict(zip(columns, values))
            key = row['Input.prompt_id']
            if not key.isdigit() or not 0 <= int(key) < len(prompts) or row['Input.caption'] != prompts[int(key)]['prompt']:
                raise ValueError('annotation caption does not match canonical prompt')
            # Deliberately do NOT inspect Answer.task-quality or worker identity.
            by_prompt[key][row['Input.image_id']] = row['Input.image_url']
        for target in selected:
            available = by_prompt[target['historical_prompt_id']]
            if len(available) != 4:
                raise ValueError('historical four-image coverage changed')
            image_id = min(available, key=lambda i: hashlib.sha256(('geneval-drift-image-v1|'+target['historical_prompt_id']+'|'+i).encode()).hexdigest())
            assets.append({'source': source, 'prompt_id': target['prompt_id'], 'historical_image_id': image_id,
                           'source_image_url': available[image_id], 'image_sha256': None,
                           'bridge_subset': target['bridge_subset'], 'state': 'planned_not_downloaded'})
        if file_hash(path) != pairing['by_source'][filename]['sha256']:
            raise ValueError('source changed during selection')
    generator_document = json.loads(generator_freeze.read_text(encoding='utf-8'))
    if set(generator_document['models']) != {'sdxl','qwen_image'}:
        raise ValueError('expected frozen SDXL/Qwen model definitions')
    return {'schema_version': 1, 'kind': 'original_geneval_drift_design_not_experiment_results',
            'state': 'planned_environment_and_human_bridge_required',
            'selection': 'SHA256 within category,4/category,first per category nested bridge; no quality/score selection',
            'prompt_file_sha256': file_hash(prompt_file), 'annotation_sha256': {k:v['sha256'] for k,v in pairing['by_source'].items()},
            'generator_freeze_sha256': file_hash(generator_freeze), 'new_generator_definitions': generator_document['models'],
            'source_sha256': file_hash(Path(__file__)), 'prompt_count': len(selected),
            'category_counts': dict(Counter(row['category'] for row in selected)),
            'prompts': selected, 'historical_assets': assets,
            'planned_pool': {'historical_images':48,'new_generated_images':48,'total_images':96,
                             'nested_bridge_images':24,'independent_reviewers_minimum':2},
            'measurement': {'reference': 'new uniform binary human judgments; old ordinal labels stay separate',
                            'overall_primary': 'mean of six category-level automatic minus human acceptance gaps',
                            'time_claim': 'cross-generator measurement stability,not causal longitudinal drift'},
            'excluded_main_source': 'CLIP retrieval is not a text-to-image generator; historical coverage control only'}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path('external/GenEval-original-20261019'))
    parser.add_argument('--generator-freeze',type=Path,required=True)
    parser.add_argument('--repair-known-splits',action='store_true')
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if not args.output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('new design output must stay under project Temp')
    result=freeze(args.root,args.generator_freeze,args.repair_known_splits)
    publish(args.output,result)
    print(json.dumps({'kind':result['kind'],'prompts':result['prompt_count'],'planned_pool':result['planned_pool'],
                      'output':str(args.output)}))
