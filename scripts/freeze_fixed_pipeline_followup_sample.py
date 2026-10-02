"""Freeze conservative, label-free follow-up membership before new inference."""
import csv
import hashlib
import json
from pathlib import Path
import re
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
try:
    from .audit_unused_prompt_components import components
except ImportError:
    from audit_unused_prompt_components import components

ROOT = Path(__file__).resolve().parents[1]
digest = lambda value: hashlib.sha256(value.encode('utf-8')).hexdigest()


def sample_seen(rows, group_component, reserved_ids, limit=2500):
    if limit<1 or not reserved_ids<={r['sample_id'] for r in rows}:
        raise ValueError('invalid budget or reserved membership')
    selected = [r for r in rows if r['sample_id'] in reserved_ids]
    if len(selected)>limit:
        raise ValueError('reserved seen pairs exceed budget')
    buckets = {}
    for row in rows:
        if row['sample_id'] not in reserved_ids:
            buckets.setdefault(group_component[row['prompt_group']], []).append(row)
    for bucket in buckets.values():
        bucket.sort(key=lambda r:(digest(r['sample_id']), r['sample_id']))
    order = sorted(buckets, key=lambda c:(digest(c),c))
    offset = 0
    while len(selected)<limit:
        added = 0
        for component in order:
            if offset<len(buckets[component]):
                selected.append(buckets[component][offset])
                added += 1
                if len(selected)==limit:
                    break
        if not added:
            break
        offset += 1
    return selected


def main():
    base = ROOT / 'research/artifacts'
    manifest_output = base / 'fixed_pipeline_followup_manifest.csv'
    receipt_output = base / 'fixed_pipeline_followup_sample_freeze.json'
    if manifest_output.exists() or receipt_output.exists():
        raise FileExistsError('refusing to overwrite sample freeze')
    inventory_path = base / 'unused_prompt_candidate_inventory.json'
    inventory = json.loads(inventory_path.read_text(encoding='utf-8'))
    for name, sha in inventory['source_sha256'].items():
        if hashlib.sha256((base/name).read_bytes()).hexdigest()!=sha:
            raise ValueError('inventory sources changed')
    full_path = base / 'evalmuse_full_manifest.csv'
    with full_path.open(encoding='utf-8',newline='') as handle:
        rows = list(csv.DictReader(handle))
    if len({r['sample_id'] for r in rows})!=len(rows) or any('score' in k.lower() or 'human' in k.lower() for k in rows[0]):
        raise ValueError('unique label-free metadata required')
    prompts = {r['prompt_group']:r['prompt'] for r in rows}
    names = sorted(prompts)
    matrix = TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),lowercase=True).fit_transform([prompts[g] for g in names])
    similarity = cosine_similarity(matrix)
    edges = {(names[i],names[j]) for i,j in zip(*np.where(np.triu(similarity>=.8,k=1)))}
    canonical = {}
    for group in names:
        canonical.setdefault(re.sub(r'\s+','',prompts[group].casefold()),[]).append(group)
    for group_list in canonical.values():
        edges.update(tuple(sorted((a,b))) for a,b in zip(group_list,group_list[1:]))
    candidate_ids = {r['prompt_group'] for r in inventory['candidates']}
    used = set(names)-candidate_ids
    eligible = [c for c in components(names,edges) if not set(c)&used]
    group_component = {g:'lexical_'+min(c) for c in eligible for g in c}
    eligible_rows = [r for r in rows if r['prompt_group'] in group_component]
    heldout = [r for r in eligible_rows if r['generator']=='Dreamina_v2.0Pro']
    seen = [r for r in eligible_rows if r['generator']!='Dreamina_v2.0Pro']
    reserve = set()
    for group in sorted({r['prompt_group'] for r in heldout}):
        matches = [r for r in seen if r['prompt_group']==group]
        if matches:
            reserve.add(min(matches,key=lambda r:(digest(r['sample_id']),r['sample_id']))['sample_id'])
    selected_seen = sample_seen(seen,group_component,reserve)
    selected = selected_seen+sorted(heldout,key=lambda r:(digest(r['sample_id']),r['sample_id']))
    feasible = len(selected)>=2000 and len(eligible)>=100
    protocol = ROOT / 'research/fixed_pipeline_followup_protocol_v1.md'
    receipt = dict(analysis_status='post_original_reveal_fixed_pipeline_followup_sample_only',
        human_labels_read=False, model_inference_started=False, original_split_modified=False,
        feasible=feasible, threshold=.8, eligible_components=len(eligible), eligible_groups=len(group_component),
        eligible_image_rows=len(eligible_rows), selected_seen=len(selected_seen), selected_heldout=len(heldout),
        selected_total=len(selected), reserved_seen_pairs=len(reserve),
        components=[dict(component='lexical_'+min(c),groups=c) for c in eligible],
        source_sha256=inventory['source_sha256'], inventory_sha256=hashlib.sha256(inventory_path.read_bytes()).hexdigest(),
        protocol_sha256=hashlib.sha256(protocol.read_bytes()).hexdigest(),
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        limitations='Lexical grouping is not semantic certification; prior source-label audit disclosed; no runtime freeze yet.')
    if feasible:
        exported = [dict(sample_id=r['sample_id'],prompt_group=r['prompt_group'],prompt=r['prompt'],generator=r['generator'],
            img_path=r['img_path'],experiment_pool='followup_heldout' if r['generator']=='Dreamina_v2.0Pro' else 'followup_seen',
            bootstrap_component=group_component[r['prompt_group']]) for r in selected]
        with manifest_output.open('x',encoding='utf-8',newline='') as handle:
            writer = csv.DictWriter(handle,fieldnames=list(exported[0]))
            writer.writeheader()
            writer.writerows(exported)
        receipt['manifest_sha256']=hashlib.sha256(manifest_output.read_bytes()).hexdigest()
    with receipt_output.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2)
    print(json.dumps({k:v for k,v in receipt.items() if k in ('feasible','eligible_components','eligible_groups','selected_seen','selected_heldout','selected_total')}))


if __name__=='__main__':
    main()
