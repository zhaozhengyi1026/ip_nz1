"""Label-free lexical components and a review queue; no semantic certification."""
import csv
import hashlib
import json
from pathlib import Path
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[1]


def components(names, edges):
    adjacency = {name: set() for name in names}
    for a, b in edges:
        adjacency[a].add(b)
        adjacency[b].add(a)
    remaining, result = set(names), []
    while remaining:
        todo, members = [min(remaining)], set()
        while todo:
            node = todo.pop()
            if node in members:
                continue
            members.add(node)
            todo.extend(adjacency[node]-members)
        remaining -= members
        result.append(sorted(members))
    return result


def main():
    base = ROOT / 'research/artifacts'
    output = base / 'unused_prompt_component_audit.json'
    if output.exists():
        raise FileExistsError('refusing to overwrite component audit')
    inventory_path = base / 'unused_prompt_candidate_inventory.json'
    inventory = json.loads(inventory_path.read_text(encoding='utf-8'))
    # Preserve the prior source corpus and its actual bytes.
    for name, digest in inventory['source_sha256'].items():
        if hashlib.sha256((base / name).read_bytes()).hexdigest() != digest:
            raise ValueError('inventory source changed')
    with (base / 'evalmuse_full_manifest.csv').open(encoding='utf-8', newline='') as handle:
        prompts = {r['prompt_group']: r['prompt'] for r in csv.DictReader(handle)}
    names = sorted(prompts)
    matrix = TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5), lowercase=True).fit_transform([prompts[n] for n in names])
    similarity = cosine_similarity(matrix)
    edges = {(names[i], names[j]) for i,j in zip(*np.where(np.triu(similarity >= .9, k=1)))}
    equivalent = {}
    for name in names:
        canonical = re.sub(r'\s+', '', prompts[name].casefold())
        equivalent.setdefault(canonical, []).append(name)
    for members in equivalent.values():
        for a, b in zip(members, members[1:]):
            edges.add(tuple(sorted((a,b))))
    candidate_ids = {r['prompt_group'] for r in inventory['candidates']}
    used = set(names)-candidate_ids
    all_components = components(names, edges)
    candidate_components = [dict(members=c, intersects_used=bool(set(c)&used),
        candidate_members=sorted(set(c)&candidate_ids)) for c in all_components if set(c)&candidate_ids]
    retained = [c for c in candidate_components if not c['intersects_used']]
    queue = []
    positions = {name:i for i,name in enumerate(names)}
    for component in retained:
        for name in component['candidate_members']:
            eligible = sorted(used)
            nearest = max(eligible, key=lambda other:(similarity[positions[name],positions[other]],other))
            score = float(similarity[positions[name],positions[nearest]])
            if score >= .8:
                queue.append(dict(candidate_group=name, used_group=nearest, similarity=score,
                    candidate_prompt=prompts[name], used_prompt=prompts[nearest]))
    receipt = dict(human_labels_read=False, split_modified=False, inference_started=False,
        inventory_sha256=hashlib.sha256(inventory_path.read_bytes()).hexdigest(),
        threshold=.9, review_queue_threshold=.8, edges=len(edges),
        candidate_components=candidate_components, retained_component_count=len(retained),
        retained_candidate_groups=sum(len(c['candidate_members']) for c in retained),
        nearest_used_review_queue=sorted(queue,key=lambda r:(-r['similarity'],r['candidate_group'])),
        limitation='Lexical connected components only. Review queue incomplete for semantic paraphrases. No new test split or isolation guarantee.')
    with output.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2,ensure_ascii=True)
    print(json.dumps(dict(retained_components=len(retained), retained_candidate_groups=receipt['retained_candidate_groups'],
                         nearest_used_review_candidates=len(queue), lexical_edges=len(edges))))


if __name__ == '__main__':
    main()
