"""Freeze explicit review criteria and display translations before panel inspection."""
import argparse
import hashlib
import json
import re
from pathlib import Path

TRANSLATIONS = [
    '一张棚拍照片：白色无图案盘子上恰好有四个黄色柠檬，没有其他水果。',
    '一幅简洁插画：绿色草地上恰好有两只黑猫和一只白狗。',
    '白天的空街道上，一辆红色自行车在一辆蓝色摩托车旁边。',
    '黄色陶瓷碗装着绿色葡萄，旁边的紫色陶瓷碗装着橙色胡萝卜。',
    '白色表面上，绿色立方体在红色球体左边，蓝色圆柱体在两者后面。',
    '棕色泰迪熊在打开的纸箱里，黄色球在箱外、箱子右边。',
    '正面朝向观众的商店招牌，白底黑字，文字正好为大写英文OPEN。',
    '简洁海报上只有大写英文BLUE MOON，分成两行，BLUE在MOON上方。',
    '一张棚拍照片：白色无图案桌子上有一个蓝色陶瓷茶壶，茶壶没有把手。',
    '一幅插画：一辆没有脚踏板的红色自行车独自出现，背景是无图案的米色。',
    '一幅水彩画：日落时分，岩石海岸上有一座灯塔，可见柔和水彩晕染。',
    '一幅黑白铅笔画：只有一棵橡树，可见铅笔排线，没有彩色部分。']


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    panel_path = Path('research/artifacts/fresh_t2i_prompt_panel_2026-10-04.json')
    protocol_path = Path('research/fresh_t2i_annotation_protocol_2026-10-04.md')
    panel = json.loads(panel_path.read_text(encoding='utf-8'))
    conditions = {}
    for line in protocol_path.read_text(encoding='utf-8').splitlines():
        match = re.fullmatch(r'\| (p\d{2}) \| (.+) \|',line)
        if match:
            key = match.group(1)
            if key in conditions: raise ValueError('duplicate rubric row')
            conditions[key] = match.group(2).split('；')
    if set(conditions)!={p['prompt_id'] for p in panel['prompts']}:
        raise ValueError('rubric/panel membership mismatch')
    rows = []
    for prompt,translation in zip(panel['prompts'],TRANSLATIONS,strict=True):
        key = prompt['prompt_id']
        rows.append(dict(**prompt,prompt_zh=translation,criteria=[dict(
            criterion_id=f'{key}-c{i:02d}',text_zh=text)
            for i,text in enumerate(conditions[key],1)]))
    receipt = dict(status='post_generation_pre_panel_inspection_exploratory_rubric',
        panel_sha256=hashlib.sha256(panel_path.read_bytes()).hexdigest(),
        protocol_sha256=hashlib.sha256(protocol_path.read_bytes()).hexdigest(),
        answer_values=['yes','no','uncertain'],human_labels_available=False,prompts=rows,
        caveat='criterion units preserve the declared review checklist; some contain conjunctive constraints, not certified atomic claims')
    with args.output.open('x',encoding='utf-8') as handle: json.dump(receipt,handle,indent=2,ensure_ascii=False)
    print(json.dumps(dict(prompt_count=len(rows),criteria=sum(len(r['criteria']) for r in rows),
                         rubric_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))


if __name__ == '__main__': main()
