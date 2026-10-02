"""Label-free feasibility inventory, not a new blinded test or semantic clearance."""
import csv
import hashlib
import json
from pathlib import Path
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

ROOT = Path(__file__).resolve().parents[1]


def main():
    base = ROOT / 'research/artifacts'
    output = base / 'unused_prompt_candidate_inventory.json'
    if output.exists():
        raise FileExistsError('refusing to overwrite inventory')
    names = ('evalmuse_full_manifest.csv', 'evalmuse_experiment_manifest_3000.csv',
             'evalmuse_replacement_development_400_manifest.csv', 'evalmuse_pilot_400_manifest.csv',
             'evalmuse_smoke_manifest_10.csv')
    sources, tables = {}, {}
    for name in names:
        path = base / name
        sources[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        with path.open(encoding='utf-8', newline='') as handle:
            tables[name] = list(csv.DictReader(handle))
        if any(any('human' in k.lower() or 'score' in k.lower() for k in row) for row in tables[name]):
            raise ValueError('inventory must use label-free metadata')
    groups = {}
    for row in tables[names[0]]:
        group = row['prompt_group']
        existing = groups.setdefault(group, dict(prompt=row['prompt'], rows=[]))
        if existing['prompt'] != row['prompt']:
            raise ValueError('inconsistent text within prompt group')
        existing['rows'].append(row)
    used = {row['prompt_group'] for name in names[1:] for row in tables[name]}
    if not used <= set(groups):
        raise ValueError('used prompts absent from universe')
    candidates, previous = sorted(set(groups)-used), sorted(used)
    if candidates:
        transform = TfidfVectorizer(analyzer='char_wb', ngram_range=(3,5), lowercase=True)
        matrix = transform.fit_transform([groups[g]['prompt'] for g in previous+candidates])
        similarities = cosine_similarity(matrix[len(previous):], matrix[:len(previous)])
        canonical = lambda text: re.sub(r'\s+', '', text.casefold())
        canonical_used = {canonical(groups[g]['prompt']) for g in previous}
        records = []
        for i, group in enumerate(candidates):
            best = int(similarities[i].argmax())
            equivalent = canonical(groups[group]['prompt']) in canonical_used
            score = float(similarities[i,best])
            rows = groups[group]['rows']
            records.append(dict(prompt_group=group, image_rows=len(rows),
                dreamina_rows=sum(r['generator']=='Dreamina_v2.0Pro' for r in rows),
                closest_used_group=previous[best], max_text_similarity=score,
                whitespace_case_equivalent_to_used=equivalent, passes_text_diagnostic=not equivalent and score<.9))
    else:
        records = []
    retained = [r for r in records if r['passes_text_diagnostic']]
    receipt = dict(human_labels_read=False, split_modified=False, model_inference_started=False,
        known_used_manifest_scope=list(names[1:]), source_sha256=sources,
        universe_groups=len(groups), known_used_groups=len(used), candidate_groups=len(records),
        diagnostic_retained_groups=len(retained), diagnostic_retained_images=sum(r['image_rows'] for r in retained),
        diagnostic_retained_dreamina_images=sum(r['dreamina_rows'] for r in retained), candidates=records,
        limitation='Manifest-based non-use only; raw source labels were previously audited. Not new unseen labels, semantic isolation or a prospective study. Other historical exposures may exist.',
        similarity='char_wb TF-IDF3–5 cosine, joint used/candidate fit; threshold0.9; whitespace/case equivalence retains symbols')
    with output.open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps({k:v for k,v in receipt.items() if k.endswith('_groups') or k.endswith('_images')}))


if __name__ == '__main__':
    main()
