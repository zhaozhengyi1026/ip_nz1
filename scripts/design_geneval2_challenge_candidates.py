"""Deterministic text-only challenge candidates, never image ground truth."""
import argparse
import hashlib
import json
from pathlib import Path

NUMBERS={1:'one',2:'two',3:'three',5:'five',6:'six'}

def question(skill,text,target):
    return {'skill':skill,'question':text,'prompt_required_answer':target}

def entity(noun,plural,count=1,color=None):
    text=NUMBERS[count]+' '+((color+' ') if color else '')+(noun if count==1 else plural)
    conditions=[question('count',f'How many {plural} are in the image?',NUMBERS[count]),
                question('object',f'Are there any {plural} in the image?','Yes')]
    if color:conditions.append(question('attribute',f'Are the {plural} {color}?','Yes'))
    return text,conditions

def build_candidates():
    pairs=[]
    configs={
      'development':{'count':('croissant','croissants'),'extras':[('pig','pigs','red'),('raccoon','raccoons','green')],
                     'binding':[('mug','mugs'),('bowl','bowls')],'binding_extra':('plate','plates','green'),
                     'position':[('cube','cubes'),('pyramid','pyramids')],'position_extra':('sphere','spheres','green')},
      'reserved_objects':{'count':('bagel','bagels'),'extras':[('cat','cats','red'),('dog','dogs','green')],
                          'binding':[('bottle','bottles'),('vase','vases')],'binding_extra':('basket','baskets','green'),
                          'position':[('star','stars'),('triangle','triangles')],'position_extra':('circle','circles','green')}}
    def add_pair(split,family,condition,variants,probe,required):
        pair_id=f'{split}-{family}-{condition}'
        pairs.append({'pair_id':pair_id,'split':split,'family':family,'condition':condition,
                      'variants':[{'candidate_id':pair_id+'-'+letter,**value} for letter,value in zip('ab',variants)],
                      'shared_contrast_probe':{'question':probe,'prompt_required_answers':required},
                      'image_reference_status':'not_generated_not_reviewed'})
    for split,c in configs.items():
        noun,plural=c['count']
        for condition,counts,extra in [('ordinary_2_vs_3',(2,3),False),('clear_5_vs_6',(5,6),False),('context_5_vs_6',(5,6),True)]:
            variants=[]
            for count in counts:
                text,qs=entity(noun,plural,count)
                if extra:
                    for n,p,color in c['extras']:
                        t,q=entity(n,p,color=color);text+=' and '+t;qs+=q
                variants.append({'prompt':text+'.','conditions':qs})
            add_pair(split,'count',condition,variants,f'How many {plural} are in the image?',[NUMBERS[n] for n in counts])
        for family in ['binding','position']:
            for condition in ['plain','context']:
                variants=[]
                for index in range(2):
                    a,b=c[family];colors=('red','blue') if family=='position' or index==0 else ('blue','red')
                    at,aq=entity(*a,color=colors[0]);bt,bq=entity(*b,color=colors[1]);qs=aq+bq
                    if family=='binding':text=at+' and '+bt
                    else:
                        direction='left' if index==0 else 'right'
                        text=at+f' is to the {direction} of '+bt+' in the image'
                        qs.append(question('position',f'Is the {a[0]} to the {direction} of the {b[0]}?','Yes'))
                    if condition=='context':
                        n,p,color=c[family+'_extra'];t,q=entity(n,p,color=color)
                        text+=(', with '+t+' also in the image') if family=='position' else (' and '+t)
                        qs+=q
                    variants.append({'prompt':text+'.','conditions':qs})
                probe=(f'Are the {c[family][0][1]} red?' if family=='binding' else f'Is the {c[family][0][0]} to the left of the {c[family][1][0]}?')
                add_pair(split,family,condition,variants,probe,['Yes','No'])
    document={'schema_version':1,'scope':'text_candidates_not_validated_benchmark','pairs':pairs,
              'pair_count':len(pairs),'prompts':2*len(pairs),'planned_images_for_two_generators':4*len(pairs),
              'generated_images':0,'human_reviewed_images':0,
              'reserved_split_limit':'reserved object combinations only; not a held-out template experiment',
              'gold_limit':'prompt-required answers only; no generated image correctness labels yet',
              'human_policy':'single reviewer; yes/no/uncertain; bulk-fill disclosed and never claimed to be independent atom judgments',
              'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    return document

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    value=build_candidates();a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False)
    print(json.dumps({k:value[k] for k in ['scope','pair_count','prompts','planned_images_for_two_generators','generated_images']}))

if __name__=='__main__':main()
