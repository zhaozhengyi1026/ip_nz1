"""Bind challenge candidates to paired-seed panels without altering pilot data."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import re

SCHEMA='geneval2_challenge_v1'
SEED_OFFSET=1000000
NOUNS={'croissant':('牛角包','个'),'bagel':('贝果面包','个'),'pig':('猪','只'),'raccoon':('浣熊','只'),
       'cat':('猫','只'),'dog':('狗','只'),'mug':('马克杯','个'),'bowl':('碗','个'),'plate':('盘子','个'),
       'bottle':('瓶子','个'),'vase':('花瓶','个'),'basket':('篮子','个'),'cube':('立方体','个'),
       'pyramid':('金字塔形物体','个'),'sphere':('球体','个'),'star':('星形物体','个'),
       'triangle':('三角形物体','个'),'circle':('圆形物体','个')}
NUMBERS={'one':'1','two':'2','three':'3','five':'5','six':'6'}
COLORS={'red':'红色','blue':'蓝色','green':'绿色'}

def file_hash(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def noun(word):
    key=word if word in NOUNS else word[:-1] if word.endswith('s') else word
    if key not in NOUNS:raise ValueError('unknown noun '+word)
    return NOUNS[key]

def entity_zh(text):
    m=re.fullmatch(r'(one|two|three|five|six) (?:(red|blue|green) )?(\w+)',text)
    if not m:raise ValueError('unknown entity '+text)
    n,unit=noun(m[3]);return NUMBERS[m[1]]+unit+(COLORS[m[2]]+'的' if m[2] else '')+n

def prompt_zh(text):
    text=text.removesuffix('.')
    m=re.fullmatch(r'(.+?) is to the (left|right) of (.+?) in the image(?:, with (.+?) also in the image)?',text)
    if m:
        out=entity_zh(m[1])+'在'+entity_zh(m[3])+('左侧' if m[2]=='left' else '右侧')+'（以观看者视角判断）'
        if m[4]:out+='，图中另外还有'+entity_zh(m[4])
        return out+'。'
    return '和'.join(entity_zh(part) for part in text.split(' and '))+'。'

def question_zh(text):
    m=re.fullmatch(r'How many (\w+) are in the image\?',text)
    if m:return '图中有多少'+noun(m[1])[0]+'？'
    m=re.fullmatch(r'Are there any (\w+) in the image\?',text)
    if m:return '图中有'+noun(m[1])[0]+'吗？'
    m=re.fullmatch(r'Are the (\w+) (red|blue|green)\?',text)
    if m:return '图中的'+noun(m[1])[0]+'是'+COLORS[m[2]]+'的吗？'
    m=re.fullmatch(r'Is the (\w+) to the (left|right) of the (\w+)\?',text)
    if m:return '图中的'+noun(m[1])[0]+'在'+noun(m[3])[0]+('左侧' if m[2]=='left' else '右侧')+'吗（以观看者视角判断）？'
    raise ValueError('unknown question '+text)

def validate_panel(rows):
    if not rows or any(r.get('panel_schema')!=SCHEMA for r in rows):raise ValueError('explicit challenge schema required')
    if len({r['prompt_id'] for r in rows})!=len(rows) or len({r['prompt'] for r in rows})!=len(rows):raise ValueError('duplicate prompt')
    pairs={}
    for r in rows:
        if r['atom_count']!=len(r['vqa_list']) or len(r['skills'])!=len(r['vqa_list']) or not r['vqa_list']:raise ValueError('condition count/skills mismatch')
        if r['paired_seed']!=6910+r['source_row_index_0based'] or r['source_row_index_0based']<SEED_OFFSET:raise ValueError('challenge seed mismatch')
        if r['variant'] not in ('a','b'):raise ValueError('invalid pair variant')
        pairs.setdefault(r['pair_id'],[]).append(r)
        for (q,a),s in zip(r['vqa_list'],r['skills']):
            if s not in ('count','object','attribute','position') or not q.endswith('?'):raise ValueError('invalid question')
            if (a not in NUMBERS if s=='count' else a!='Yes'):raise ValueError('main scoring requires number or Yes; negative contrast probes remain separate')
    for pair in pairs.values():
        if len(pair)!=2 or {r['variant'] for r in pair}!={'a','b'} or len({r['paired_seed'] for r in pair})!=1:raise ValueError('incomplete or unpaired seed group')
    return {'panel_schema':SCHEMA,'prompts':len(rows),'pairs':len(pairs),'questions':sum(len(r['vqa_list']) for r in rows)}

def prepare(candidates,base_freeze,output):
    if output.exists():raise FileExistsError(output)
    doc=json.loads(candidates.read_text(encoding='utf-8'));base=json.loads(base_freeze.read_text(encoding='utf-8'))
    if doc.get('generated_images')!=0 or doc.get('human_reviewed_images')!=0:raise ValueError('expected ungenerated candidate design')
    all_rows=[]
    for i,pair in enumerate(doc['pairs']):
        for letter,value in zip('ab',pair['variants']):
            all_rows.append({'panel_schema':SCHEMA,'prompt_id':value['candidate_id'],'prompt':value['prompt'],
                'atom_count':len(value['conditions']),'atom_count_definition':'evaluation_condition_count_not_original_benchmark_atomicity',
                'source_row_index_0based':SEED_OFFSET+i,'source_index_definition':'compatibility_seed_offset_not_original_source_row',
                'paired_seed':6910+SEED_OFFSET+i,'pair_id':pair['pair_id'],'variant':letter,'split':pair['split'],'family':pair['family'],
                'vqa_list':[[q['question'],q['prompt_required_answer']] for q in value['conditions']],
                'skills':[q['skill'] for q in value['conditions']]})
    groups={'development':[r for r in all_rows if r['split']=='development'],
            'reserved_objects':[r for r in all_rows if r['split']=='reserved_objects']}
    groups['canary']=groups['development'][:2]
    for rows in groups.values():validate_panel(rows)
    output.mkdir(parents=True)
    receipts={}
    for name,rows in groups.items():
        panel=output/(name+'-panel.json')
        panel.write_text(json.dumps(rows,indent=2)+'\n',encoding='utf-8')
        freeze=copy.deepcopy(base)
        freeze.update(purpose='single_reviewer_challenge_extension_not_original_reproduction',panel_sha256=file_hash(panel),
                      seed_rule='6910 + compatibility seed offset; same pair variants and generators share a seed',
                      parent_freeze_sha256=file_hash(base_freeze),candidate_sha256=file_hash(candidates),panel_schema=SCHEMA)
        (output/(name+'-generators.json')).write_text(json.dumps(freeze,indent=2)+'\n',encoding='utf-8')
        translated={'schema_version':1,'panel_sha256':file_hash(panel),'translation_role':'display_aid_not_image_gold','items':[]}
        for row in rows:
            translated['items'].append({'prompt_id':row['prompt_id'],'prompt_en':row['prompt'],'prompt_zh':prompt_zh(row['prompt']),
                'questions':[{'question_en':q,'expected_en':a,'question_zh':question_zh(q),'expected_zh':'是' if a=='Yes' else NUMBERS[a]} for q,a in row['vqa_list']]})
        (output/(name+'-translations.json')).write_text(json.dumps(translated,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
        receipts[name]=validate_panel(rows)
    receipt={'created_utc':datetime.now(timezone.utc).isoformat(),'groups':receipts,'models_unchanged':base['models']==freeze['models'],
             'candidate_sha256':file_hash(candidates),'source_sha256':file_hash(Path(__file__)),
             'negative_shared_probes_not_in_official_main_scores':True,'generated_images':0,'human_labels':0}
    (output/'preparation-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    return receipt

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['candidates','base-freeze','output']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();print(json.dumps(prepare(a.candidates,a.base_freeze,a.output)))
