"""Freeze lexical-component development/reserve membership without reading ratings."""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from audit_unused_prompt_components import components


def split_clusters(clusters):
    if not clusters or any(not c for c in clusters):
        raise ValueError('empty components')
    flat = [k for c in clusters for k in c]
    if len(flat) != len(set(flat)):
        raise ValueError('overlapping components')
    clusters = [sorted(c) for c in clusters]
    order = sorted(clusters, key=lambda c: (hashlib.sha256(
        ('6910:genai-development:' + '|'.join(c)).encode()).hexdigest(), c))
    count = math.ceil(.2 * len(order))
    return order[:count], order[count:]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prompts', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    projected = json.loads(args.prompts.read_text(encoding='utf-8'))
    if projected['rating_values_decoded'] is not False:
        raise ValueError('rating-blind projection required')
    rows = projected['samples']
    prompts = {r['prompt_group']: r['prompt'] for r in rows}
    if len(prompts) != 1600 or len(rows) != len(prompts):
        raise ValueError('incorrect membership')
    names = sorted(prompts)
    matrix = TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5), lowercase=True).fit_transform(
        [prompts[k] for k in names])
    similarity = cosine_similarity(matrix)
    edges = {(names[i], names[j]) for i,j in zip(*np.where(np.triu(similarity >= .8, k=1)))}
    exact = {}
    for name in names:
        exact.setdefault(re.sub(r'\s+', '', prompts[name].casefold()), []).append(name)
    for members in exact.values():
        edges.update(zip(members, members[1:]))
    clusters = components(names, edges)
    development, reserve = split_clusters(clusters)
    report = dict(status='label_value_blind_membership_freeze_not_confirmation_protocol',
                  lexical_threshold=.8, similarity_rule='within-candidate char_wb TF-IDF3-5 cosine',
                  exact_rule='whitespace removed and casefold',
                  allocation_rule='first ceil(20% components) in SHA256(6910:genai-development:joined_sorted_ids) order',
                  candidate_prompts=len(names), components=len(clusters), edges=sorted(edges),
                  development_components=development, reserve_components=reserve,
                  development_prompts=sum(map(len, development)), reserve_prompts=sum(map(len, reserve)),
                  cross_split_lexical_edges=0,
                  semantic_independence_certified=False, image_duplication_checked=False,
                  inference_started=False, rating_values_decoded=False,
                  response_contains_rating_bytes=True, revision=projected['revision'],
                  source_url=projected['source_url'], raw_response_sha256=projected['raw_response_sha256'],
                  input_sha256=hashlib.sha256(args.prompts.read_bytes()).hexdigest(),
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                  components_source_sha256=hashlib.sha256(Path('scripts/audit_unused_prompt_components.py').read_bytes()).hexdigest())
    with args.output.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({k:v for k,v in report.items() if k not in ('edges','development_components','reserve_components')}))


if __name__ == '__main__':
    main()
