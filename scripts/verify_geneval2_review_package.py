"""Check opaque review assets against private identities and original pixels.

Only an offline package consistency check, never human reliability evidence.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def verify(review,identity,panel_path,generation):
    from PIL import Image
    html=(review/'index.html').read_text(encoding='utf-8')
    payload,_=json.JSONDecoder().raw_decode(html.split('const DATA=',1)[1])
    private=json.loads(identity.read_text(encoding='utf-8'))
    panel={r['prompt_id']:r for r in json.loads(panel_path.read_text(encoding='utf-8'))}
    if payload['data_origin']!='human_review' or payload['review_set_sha256']!=sha(identity):raise ValueError('human review identity hash mismatch')
    if private['panel_sha256']!=sha(panel_path):raise ValueError('panel identity mismatch')
    if set(payload)!={'schema_version','data_origin','review_set_sha256','items'}:raise ValueError('unexpected public metadata')
    mapped={r['item_id']:r for r in private['items']}
    if len(mapped)!=len(private['items']) or len(payload['items'])!=len(mapped):raise ValueError('item coverage mismatch')
    originals={}
    for run in generation:
        config=json.loads((run/'run.json').read_text(encoding='utf-8'))['config']
        for task in config['tasks']:
            if task['sample_id'] in originals:raise ValueError('duplicate generation sample')
            originals[task['sample_id']]=(task,run/'samples'/task['sample_id']/'image.png')
    if len(mapped)!=len(originals) or {r['sample_id'] for r in mapped.values()}!=set(originals):raise ValueError('full generation identity required')
    seen=set();conditions=0
    for item in payload['items']:
        if set(item)!={'item_id','image_sha256','display_image_sha256','image','prompt_en','prompt_zh','conditions'}:raise ValueError('unexpected public item field')
        ident=item['item_id']
        if not re.fullmatch(r'item-[0-9a-f]{24}',ident) or ident in seen or ident not in mapped:raise ValueError('unsafe or duplicate item')
        seen.add(ident);mapping=mapped[ident];task,original=originals[mapping['sample_id']]
        if task['prompt_id']!=mapping['prompt_id']:raise ValueError('generation and review prompt identity mismatch')
        source=panel[mapping['prompt_id']]
        if item['prompt_en']!=source['prompt'] or not item['prompt_zh'].strip():raise ValueError('prompt or translation mismatch')
        if [(q['question_en'],q['expected_en']) for q in item['conditions']]!=[tuple(q) for q in source['vqa_list']]:raise ValueError('English question or target mismatch')
        for q in item['conditions']:
            if set(q)!={'question_en','expected_en','question_zh','expected_zh'} or not q['question_zh'].strip() or not q['expected_zh'].strip():raise ValueError('question metadata or translation missing')
        if item['image']!='images/'+ident+'.png':raise ValueError('unsafe asset path')
        display=review/item['image']
        if sha(original)!=mapping['image_sha256'] or item['image_sha256']!=mapping['image_sha256'] or sha(display)!=item['display_image_sha256']:raise ValueError('image hash mismatch')
        with Image.open(original) as a,Image.open(display) as b:
            a.load();b.load()
            if a.mode!=b.mode or a.size!=b.size or a.tobytes()!=b.tobytes() or b.info or b.getexif():raise ValueError('pixels changed or PNG metadata retained')
        conditions+=len(item['conditions'])
    if seen!=set(mapped):raise ValueError('missing identity')
    allowed={'index.html','package-receipt.json'}|{'images/'+i+'.png' for i in seen}
    extra={p.relative_to(review).as_posix() for p in review.rglob('*') if p.is_file()}-allowed
    if any(not (name.startswith('README') and '/' not in name) for name in extra):raise ValueError('unexpected distribution file')
    return {'scope':'offline_package_consistency_not_human_validation','passed':True,'images':len(seen),
            'atomic_questions':conditions,'panel_sha256':sha(panel_path),'identity_sha256':sha(identity),
            'html_sha256':sha(review/'index.html'),'pixels_identical':True,'metadata_removed':True,'public_field_allowlist_passed':True}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['review','identity','panel','output']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--generation',type=Path,nargs='+',required=True);a=p.parse_args()
    result=verify(a.review,a.identity,a.panel,a.generation)
    with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
    print(json.dumps(result))
