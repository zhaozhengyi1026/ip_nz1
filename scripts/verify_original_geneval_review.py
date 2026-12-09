"""Independent field, identity and pixel validation for the whole-image bridge package."""
import argparse,hashlib,json,re
from pathlib import Path
from PIL import Image

def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def verify(review,identity,stage):
    html=(review/'index.html').read_text(encoding='utf-8')
    data,_=json.JSONDecoder().raw_decode(html.split('const DATA=',1)[1])
    private=json.loads(identity.read_text(encoding='utf-8'))
    assert set(data)=={'schema_version','study_kind','data_origin','review_set_sha256','protocol_sha256','instructions_zh','instructions_en','items'}
    assert data['study_kind']==private['study_kind'] and data['data_origin']=='human_review'
    n={'original_geneval_drift_bridge':6,'original_geneval_drift_pilot_extension':18}[data['study_kind']]
    assert data['review_set_sha256']==sha(identity) and data['protocol_sha256']==private['protocol_sha256']
    panel_path=stage/'inputs/bridge-panel.json';panel={r['prompt_id']:r for r in json.loads(panel_path.read_text(encoding='utf-8'))}
    assert private['panel_sha256']==sha(panel_path)
    translated={r['prompt_id']:r for r in json.loads((stage/'inputs/bridge-translations.json').read_text(encoding='utf-8'))['items']}
    mapped={r['item_id']:r for r in private['items']};seen=set()
    assert len(panel)==n and len(data['items'])==len(mapped)==4*n
    assert all({r['source'] for r in mapped.values() if r['prompt_id']==p}=={'sdv2_historical','if_xl_historical','sdxl','qwen_image'} for p in panel)
    for item in data['items']:
        assert set(item)=={'item_id','image_sha256','display_image_sha256','image','prompt_en','prompt_zh'}
        ident=item['item_id'];assert re.fullmatch('item-[0-9a-f]{24}',ident) and ident not in seen and ident in mapped
        seen.add(ident);r=mapped[ident];tr=translated[r['prompt_id']]
        assert item['prompt_en']==tr['prompt_en']==panel[r['prompt_id']]['prompt']
        assert item['prompt_zh']==tr['prompt_zh'] and item['image']=='images/'+ident+'.png'
        assert r['metadata']==panel[r['prompt_id']]['metadata']
        original=Path(r['image_path']);display=review/item['image']
        assert sha(original)==r['image_sha256']==item['image_sha256'] and sha(display)==item['display_image_sha256']
        with Image.open(original) as a,Image.open(display) as b:
            a.load();b.load();assert a.mode==b.mode and a.size==b.size and a.tobytes()==b.tobytes()
            assert not b.info and not b.getexif()
    assert seen==set(mapped)
    allowed={'index.html','package-receipt.json','README-zh.txt'}|{'images/'+i+'.png' for i in seen}
    assert all(p.relative_to(review).as_posix() in allowed for p in review.rglob('*') if p.is_file())
    return {'scope':'whole_image_review_package_not_human_results','passed':True,'images':4*n,'whole_judgments':4*n,'atomic_questions':0,
            'identity_sha256':sha(identity),'html_sha256':sha(review/'index.html'),'pixels_identical':True,'metadata_removed':True,'public_allowlist_passed':True}

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['review','identity','stage','output']:p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args();r=verify(a.review,a.identity,a.stage)
    with a.output.open('x',encoding='utf-8') as f:json.dump(r,f,indent=2)
    print(json.dumps(r))
