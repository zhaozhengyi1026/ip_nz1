"""Freeze only the six preselected original-GenEval bridge prompts; no score-driven selection."""
import argparse,hashlib,json
from pathlib import Path

TRANSLATIONS={
 'ge1-00023':'一张电脑键盘的照片。',
 'ge1-00141':'一张画面中有马和火车的照片。',
 'ge1-00181':'一张画面中有四个手提包的照片。',
 'ge1-00295':'一张绿色冲浪板的照片。',
 'ge1-00390':'一张停止标志位于停车计时收费表上方的照片。',
 'ge1-00497':'一张画面中有橙色滑板和粉色碗的照片。'}

EXTENSION_TRANSLATIONS={
 'ge1-00020':'一张书的照片。','ge1-00048':'一张橙子的照片。','ge1-00069':'一张葡萄酒杯的照片。',
 'ge1-00171':'一张画面中有棒球手套和胡萝卜的照片。','ge1-00149':'一张画面中有人和苹果的照片。',
 'ge1-00144':'一张画面中有运动用球和牛的照片。','ge1-00240':'一张画面中有三个披萨的照片。',
 'ge1-00241':'一张画面中有四把刀的照片。','ge1-00187':'一张画面中有两把牙刷的照片。',
 'ge1-00316':'一张黄色橙子的照片。','ge1-00311':'一张绿色交通信号灯的照片。','ge1-00267':'一张红色自行车的照片。',
 'ge1-00431':'一张冰箱位于剪刀下方的照片。','ge1-00446':'一张笔记本电脑位于电视右侧的照片。',
 'ge1-00437':'一张手机位于网球拍左侧的照片。','ge1-00483':'一张画面中有红色雨伞和蓝色沙发的照片。',
 'ge1-00532':'一张画面中有紫色背包和白色雨伞的照片。','ge1-00465':'一张画面中有白色餐桌和红色汽车的照片。'}

def selected_prompts(design,subset):
    rows=[r for r in design['prompts'] if r['bridge_subset']==(subset=='bridge')]
    translations=TRANSLATIONS if subset=='bridge' else EXTENSION_TRANSLATIONS
    assert len(rows)==len(translations) and {r['prompt_id'] for r in rows}==set(translations)
    assert all(sum(r['category']==c for r in rows)==len(rows)//6 for c in {r['category'] for r in rows})
    return rows,translations

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--design',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    p.add_argument('--subset',choices=['bridge','remainder'],default='bridge')
    a=p.parse_args()
    if not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('project Temp output required')
    source=a.design.read_bytes();design=json.loads(source)
    assert design['kind']=='original_geneval_drift_design_not_experiment_results'
    rows,translation_text=selected_prompts(design,a.subset)
    assert len({r['category'] for r in rows})==6
    assert all(r['seed_for_new_generation']==6910+r['source_row_index_0based'] for r in rows)
    assert set(design['new_generator_definitions'])=={'sdxl','qwen_image'}
    a.output.mkdir(parents=True,exist_ok=False)
    panel=(json.dumps(rows,ensure_ascii=False,indent=2)+'\n').encode()
    panel_sha=hashlib.sha256(panel).hexdigest()
    (a.output/'bridge-panel.json').write_bytes(panel)
    freeze={'schema_version':1,'scope':'original_geneval_bridge_generation_not_geneval2_scoring',
            'panel_sha256':panel_sha,'parent_design_sha256':hashlib.sha256(source).hexdigest(),
            'models':design['new_generator_definitions'],'selection_changed':False}
    translations={'schema_version':1,'panel_sha256':panel_sha,
                  'items':[{'prompt_id':r['prompt_id'],'prompt_en':r['prompt'],'prompt_zh':translation_text[r['prompt_id']]} for r in rows]}
    for name,value in [('bridge-generators.json',freeze),('bridge-translations.json',translations)]:
        with (a.output/name).open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2)
    print(json.dumps({'prompts':len(rows),'new_images_planned':2*len(rows),'bridge_total_after_history':4*len(rows),'panel_sha256':panel_sha}))

if __name__=='__main__':main()
