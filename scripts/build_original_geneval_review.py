"""Build the fixed 24-image original-GenEval bridge, with a single whole-image judgment."""
import argparse,hashlib,io,json,re,secrets
from pathlib import Path
from PIL import Image
try:
    from .verify_geneval2_generation import verify
except ImportError:
    from verify_geneval2_generation import verify

RULES_ZH='按文字判断对象、明确数量、颜色和图像位置，不按美观或摄影风格评分。a/an只要求对象存在，不额外限定只能有一件；明确数量须准确。未被文字禁止的背景物件不单独算错。位置按观看者看到的图像判断。拿不准请选择“不确定”，可备注说明。'
RULES_EN='Judge objects, explicit counts, colors and image positions, without grading aesthetics or photographic style. “A/an” requires presence, not an extra exact-one constraint; explicit counts must be exact. Unrestricted background objects alone do not fail a prompt. Use the viewer’s image coordinates for positions. Choose Uncertain when unsure and optionally explain.'
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def encoded(value):return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()

def build(stage,run,history_receipt,output,identity,study_kind='original_geneval_drift_bridge'):
    if output.exists() or identity.exists():raise FileExistsError('fresh review and identity paths required')
    if not output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('project Temp output required')
    if not identity.resolve().is_relative_to(Path('data/human_reviews').resolve()) or identity.resolve().is_relative_to(output.resolve()):raise ValueError('private identity must stay under human_reviews, outside review')
    panel_path=stage/'inputs/bridge-panel.json';freeze=stage/'inputs/bridge-generators.json'
    panel=json.loads(panel_path.read_text(encoding='utf-8'));lookup={r['prompt_id']:r for r in panel}
    n=6 if study_kind=='original_geneval_drift_bridge' else 18 if study_kind=='original_geneval_drift_pilot_extension' else 0
    assert n and len(panel)==len(lookup)==n
    gate=json.loads((run/'generation-complete.json').read_text());assert gate['passed'] and gate['images']==2*n
    translations=json.loads((stage/'inputs/bridge-translations.json').read_text(encoding='utf-8'))
    assert translations['panel_sha256']==sha(panel_path)
    translated={r['prompt_id']:r for r in translations['items']}
    assert set(translated)==set(lookup)
    history=json.loads(history_receipt.read_text(encoding='utf-8'));assert history['passed'] and len(history['images'])==2*n
    sources=[]
    for r in history['images']:
        sources.append({'sample_id':r['source']+'-'+r['prompt_id']+'-image-'+r['historical_image_id'],
          'source':r['source'],'prompt_id':r['prompt_id'],'image_path':r['local_path'].replace('\\','/'),'image_sha256':r['image_sha256']})
    for key in ['sdxl','qwen_image']:
        gen=run/('generation-'+key)
        g=verify(gen,panel_path,freeze,key,stage/'scripts/generate_geneval2_pilot.py',stage/'scripts/run_geneval2_scores.py')
        assert g['complete'] and g['completed']==n and not g['uniform_images_requiring_inspection']
        for r in json.loads((gen/f'manifest-{n}.json').read_text()):
            sources.append({**r,'source':key,'image_path':(gen/'samples'/r['image_path']).as_posix()})
    assert len(sources)==4*n and len({r['sample_id'] for r in sources})==4*n
    assert {r['source'] for r in sources}=={'sdv2_historical','if_xl_historical','sdxl','qwen_image'}
    assert all(len([r for r in sources if r['prompt_id']==p])==4 for p in lookup)
    protocol={'kind':'original_geneval_bridge_whole_only_v1','instructions_zh':RULES_ZH,'instructions_en':RULES_EN}
    protocol_sha=hashlib.sha256(encoded(protocol)).hexdigest()
    private=[];items=[];assets={}
    for r in sources:
        assert sha(r['image_path'])==r['image_sha256']
        prompt=lookup[r['prompt_id']];tr=translated[r['prompt_id']]
        assert tr['prompt_en']==prompt['prompt'] and tr['prompt_zh'].strip()
        ident='item-'+secrets.token_hex(12)
        with Image.open(r['image_path']) as img:
            img.load();assert img.mode in ['RGB','RGBA'] and img.getexif().get(274) in (None,1)
            clean=Image.frombytes(img.mode,img.size,img.tobytes());buffer=io.BytesIO();clean.save(buffer,format='PNG')
        data=buffer.getvalue();assets[ident+'.png']=data
        private.append({'item_id':ident,**r,'category':prompt['category'],'metadata':prompt['metadata']})
        items.append({'item_id':ident,'image_sha256':r['image_sha256'],'display_image_sha256':hashlib.sha256(data).hexdigest(),
                      'image':'images/'+ident+'.png','prompt_en':prompt['prompt'],'prompt_zh':tr['prompt_zh']})
    identity_doc={'schema_version':1,'study_kind':study_kind,'protocol_sha256':protocol_sha,
                  'panel_sha256':sha(panel_path),'history_receipt_sha256':sha(history_receipt),'items':private}
    identity_bytes=encoded(identity_doc);identity_sha=hashlib.sha256(identity_bytes).hexdigest()
    secrets.SystemRandom().shuffle(items)
    payload={'schema_version':1,'study_kind':study_kind,'data_origin':'human_review',
             'review_set_sha256':identity_sha,'protocol_sha256':protocol_sha,'instructions_zh':RULES_ZH,'instructions_en':RULES_EN,'items':items}
    layout=Path('scripts/templates/geneval2_review.html');js=Path('scripts/templates/original_geneval_review.js')
    head=layout.read_text(encoding='utf-8').split('<script>',1)[0]
    head=re.sub(r'<title>.*?</title>','<title>图片核对</title>',head)
    script=js.read_text(encoding='utf-8').replace('/*__ORIGINAL_REVIEW_DATA__*/null',json.dumps(payload,ensure_ascii=False,allow_nan=False).replace('<','\\u003c'))
    html=head+'<script>\n'+script+'\n</script>\n</html>\n'
    output.mkdir(parents=True,exist_ok=False);(output/'images').mkdir()
    for name,data in assets.items():
        with (output/'images'/name).open('xb') as f:f.write(data)
    with (output/'index.html').open('x',encoding='utf-8',newline='\n') as f:f.write(html)
    identity.parent.mkdir(parents=True,exist_ok=True)
    with identity.open('xb') as f:f.write(identity_bytes)
    receipt={'scope':'original_geneval_whole_only_blind_package_not_human_results','images':4*n,'whole_judgments':4*n,'atomic_questions':0,
             'identity_sha256':identity_sha,'html_sha256':sha(output/'index.html'),'protocol_sha256':protocol_sha,
             'panel_sha256':sha(panel_path),'builder_sha256':sha(__file__),'js_sha256':sha(js),'layout_sha256':sha(layout),
             'pixels_unchanged':True,'metadata_stripped':True,'private_identity_not_distributed':True}
    with (output/'package-receipt.json').open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['stage','run','history-receipt','output','private-identity']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--study-kind',choices=['original_geneval_drift_bridge','original_geneval_drift_pilot_extension'],default='original_geneval_drift_bridge')
    a=p.parse_args();print(json.dumps(build(a.stage,a.run,a.history_receipt,a.output,a.private_identity,a.study_kind)))
