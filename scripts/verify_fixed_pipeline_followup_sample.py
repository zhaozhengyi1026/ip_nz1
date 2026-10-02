"""Independently rebuild lexical groups and frozen sample; no production helpers."""
import csv
import hashlib
import json
from pathlib import Path
import re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.neighbors import NearestNeighbors

ROOT = Path(__file__).resolve().parents[1]


def read(path):
    with path.open(encoding='utf-8',newline='') as handle:
        rows = list(csv.DictReader(handle))
    if not rows or any('human' in k.lower() or 'score' in k.lower() for k in rows[0]):
        raise ValueError('label-free metadata required')
    return rows


def main():
    base = ROOT / 'research/artifacts'
    freeze = json.loads((base / 'fixed_pipeline_followup_sample_freeze.json').read_text(encoding='utf-8'))
    if any(freeze[k] is not False for k in ('human_labels_read','model_inference_started','original_split_modified')) or freeze['threshold']!=.8:
        raise ValueError('freeze status mismatch')
    for name, sha in freeze['source_sha256'].items():
        if hashlib.sha256((base/name).read_bytes()).hexdigest()!=sha:
            raise ValueError('source changed')
    for field, path in (
        ('inventory_sha256',base/'unused_prompt_candidate_inventory.json'),
        ('protocol_sha256',ROOT/'research/fixed_pipeline_followup_protocol_v1.md'),
        ('manifest_sha256',base/'fixed_pipeline_followup_manifest.csv')):
        if hashlib.sha256(path.read_bytes()).hexdigest()!=freeze[field]:
            raise ValueError('frozen input hash mismatch: '+field)
    inventory = json.loads((base/'unused_prompt_candidate_inventory.json').read_text(encoding='utf-8'))
    full = read(base/'evalmuse_full_manifest.csv')
    prompts = {}
    for row in full:
        group = row['prompt_group']
        if group in prompts and prompts[group]!=row['prompt']:
            raise ValueError('inconsistent group text')
        prompts[group] = row['prompt']
    used = {r['prompt_group'] for name in inventory['known_used_manifest_scope'] for r in read(base/name)}
    names = sorted(prompts)
    matrix = TfidfVectorizer(analyzer='char_wb',ngram_range=(3,5),lowercase=True).fit_transform([prompts[g] for g in names])
    # Radius-neighbor search plus union-find, not the producer's matrix-edge BFS.
    neighbor = NearestNeighbors(metric='cosine',algorithm='brute').fit(matrix)
    distances, indices = neighbor.radius_neighbors(matrix,radius=.2+1e-12)
    parent = {g:g for g in names}
    def find(g):
        while parent[g]!=g:
            parent[g]=parent[parent[g]]
            g=parent[g]
        return g
    def union(a,b):
        ra,rb=find(a),find(b)
        parent[max(ra,rb)]=min(ra,rb)
    for i, (ds, js) in enumerate(zip(distances,indices)):
        for distance,j in zip(ds,js):
            if 1-float(distance)>=.8:
                union(names[i],names[j])
    canonical = {}
    for group in names:
        normalized = re.sub(r'\s+','',prompts[group].casefold())
        if normalized in canonical:
            union(group,canonical[normalized])
        else:
            canonical[normalized]=group
    grouped = {}
    for group in names:
        grouped.setdefault(find(group),[]).append(group)
    eligible = sorted([members for members in grouped.values() if not set(members)&used],key=lambda c:min(c))
    rebuilt_components = [dict(component='lexical_'+min(c),groups=sorted(c)) for c in eligible]
    if rebuilt_components!=freeze['components']:
        raise ValueError('independent component mismatch')
    group_component = {g:c['component'] for c in rebuilt_components for g in c['groups']}
    available = [r for r in full if r['prompt_group'] in group_component]
    held = [r for r in available if r['generator']=='Dreamina_v2.0Pro']
    seen = [r for r in available if r['generator']!='Dreamina_v2.0Pro']
    sha = lambda value:hashlib.sha256(value.encode()).hexdigest()
    reserves = set()
    for group in {r['prompt_group'] for r in held}:
        candidates = [r for r in seen if r['prompt_group']==group]
        if candidates:
            reserves.add(sorted(candidates,key=lambda r:(sha(r['sample_id']),r['sample_id']))[0]['sample_id'])
    reserved_rows = [r for r in seen if r['sample_id'] in reserves]
    buckets = {}
    for row in seen:
        if row['sample_id'] not in reserves:
            buckets.setdefault(group_component[row['prompt_group']],[]).append(row)
    flattened = []
    for component, bucket in buckets.items():
        for rank,row in enumerate(sorted(bucket,key=lambda r:(sha(r['sample_id']),r['sample_id']))):
            flattened.append((rank,sha(component),component,row))
    flattened.sort(key=lambda r:r[:3])
    selected = reserved_rows+[item[3] for item in flattened[:2500-len(reserved_rows)]]
    selected += sorted(held,key=lambda r:(sha(r['sample_id']),r['sample_id']))
    manifest = read(base/'fixed_pipeline_followup_manifest.csv')
    if len({r['sample_id'] for r in manifest})!=len(manifest) or len(manifest)!=2600:
        raise ValueError('membership uniqueness/count mismatch')
    expected = [dict(sample_id=r['sample_id'],prompt_group=r['prompt_group'],prompt=r['prompt'],generator=r['generator'],
        img_path=r['img_path'],experiment_pool='followup_heldout' if r['generator']=='Dreamina_v2.0Pro' else 'followup_seen',
        bootstrap_component=group_component[r['prompt_group']]) for r in selected]
    if manifest!=expected:
        raise ValueError('independent sample/metadata/order mismatch')
    counts = dict(eligible_components=len(eligible),eligible_groups=len(group_component),eligible_image_rows=len(available),
                  selected_seen=len(selected)-len(held),selected_heldout=len(held),selected_total=len(selected),reserved_seen_pairs=len(reserves))
    if any(freeze[k]!=v for k,v in counts.items()) or freeze['feasible'] is not True:
        raise ValueError('receipt count mismatch')
    print(json.dumps(dict(valid=True,human_labels_read=False,production_grouping_or_sampling_helpers_used=False,**counts)))


if __name__=='__main__':
    main()
