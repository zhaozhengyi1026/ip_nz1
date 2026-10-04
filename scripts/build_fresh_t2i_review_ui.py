"""Build a standalone blind checklist UI; never read the private identity map."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

ENGLISH = {
    'p01': ['Looks like a studio photograph','Exactly four lemons','The lemons are yellow','The lemons are on a plate','The plate is white with no obvious pattern','No other fruit'],
    'p02': ['Looks like a simple illustration','Exactly two cats','Both cats are black','Exactly one dog','The dog is white','The animals are on grass','The grass is green'],
    'p03': ['A bicycle is present','The bicycle is red','A motorcycle is present','The motorcycle is blue','The two vehicles are side by side','The scene is a street','No extra people or vehicles on the street','Daylight is visible'],
    'p04': ['A yellow bowl is present','The yellow bowl looks ceramic','Grapes are inside the yellow bowl','The grapes are green','A purple bowl is present','The purple bowl looks ceramic','Carrots are inside the purple bowl','The carrots are orange','The bowls are next to each other'],
    'p05': ['A cube is present','The cube is green','A sphere is present','The sphere is red','A cylinder is present','The cylinder is blue','The cube is to the left of the sphere','The cylinder is behind both','The supporting surface is white'],
    'p06': ['A teddy bear is present','The bear is brown','A cardboard box is present','The box is open','The bear is inside the box','A ball is present','The ball is yellow','The ball is outside the box','The ball is to the right of the box'],
    'p07': ['A shop sign is present','The sign faces the viewer','The text is exactly OPEN with no extra text','All four letters are uppercase and spelled correctly','The letters are black','The background is white'],
    'p08': ['Looks like a minimal poster','The text is exactly BLUE and MOON with no extra text','The letters are uppercase and spelled correctly','The two words occupy separate lines','BLUE is above MOON'],
    'p09': ['Looks like a studio photograph','Exactly one teapot','The teapot is blue','The teapot looks ceramic','The teapot has no handle (choose uncertain if not fully visible)','The teapot is on a table','The table is white with no obvious pattern'],
    'p10': ['Looks like an illustration','A bicycle is present','The bicycle is red','The bicycle has no pedals (choose uncertain if the relevant parts are unclear)','The bicycle appears alone','The background is beige with no obvious pattern'],
    'p11': ['Looks like a watercolor painting','A lighthouse is present','The lighthouse is on a coast','The coast has rocks','There are visible sunset cues','Soft watercolor washes are visible'],
    'p12': ['Looks like a pencil drawing','The picture is black and white','Exactly one tree','The tree looks like an oak (choose uncertain if you cannot identify it)','Pencil hatching is visible','No colored areas'],
}


def build(review, rubric_path, template, output):
    rubric_bytes = rubric_path.read_bytes()
    digest = hashlib.sha256(rubric_bytes).hexdigest()
    if digest != 'b199b6b9681b9e46f9961ee710be29570cab8dbd09808353d97032bbabd6d3db':
        raise ValueError('fixed rubric mismatch')
    rubric = json.loads(rubric_bytes)
    prompts = {p['prompt_id']: p for p in rubric['prompts']}
    with (review / 'images.csv').open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if reader.fieldnames != ['image_id','prompt_id','prompt','image_file','image_sha256']:
            raise ValueError('public asset fields mismatch')
        rows = list(reader)
    if len(rows) != 48 or {r['image_id'] for r in rows} != {f'r{i:03d}' for i in range(1,49)}:
        raise ValueError('anonymous image grid mismatch')
    cases = []
    for row in rows:
        p = prompts[row['prompt_id']]
        if row['prompt'] != p['prompt'] or row['image_file'] != 'images/'+row['image_id']+'.png':
            raise ValueError('public image identity mismatch')
        if hashlib.sha256((review / row['image_file']).read_bytes()).hexdigest() != row['image_sha256']:
            raise ValueError('image hash mismatch')
        if len(ENGLISH[p['prompt_id']]) != len(p['criteria']): raise ValueError('translation count mismatch')
        cases.append(dict(image_id=row['image_id'], prompt=p['prompt'], prompt_zh=p['prompt_zh'],
                          image_file=row['image_file'], criteria=[dict(**c, text_en=t)
                          for c,t in zip(p['criteria'], ENGLISH[p['prompt_id']])]))
    payload = dict(dataset='fresh-t2i-48-20261004', rubric_sha256=digest, cases=cases)
    document = template.read_text(encoding='utf-8').replace('__PAYLOAD__', json.dumps(payload,ensure_ascii=False).replace('<','\\u003c'))
    with output.open('x',encoding='utf-8') as handle: handle.write(document)
    (review/'README.txt').write_text(
        '打开 index.html 开始图片检查。请保留整个 review 文件夹，不要只复制HTML。\n'
        '只分享本文件夹，不分享上级目录；模型身份和机器答案不在本文件夹中。\n'
        '名字填写一次即可；上一张可修改；刷新会尝试恢复。请定期下载JSON备份，完成后导出英文CSV。\n'
        '恢复备份只接受本轮JSON备份，不接受CSV。没有回答的项目在CSV中保持空白。\n'
        'Open index.html. Keep this entire folder together; share only this folder, not its parent.\n'
        'Download JSON backups periodically and export the English CSV when finished.\n',encoding='utf-8')
    return dict(images=len(cases), observations=sum(len(c['criteria']) for c in cases),
                machine_scores_embedded=False, model_identity_embedded=False)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--review', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.parent.resolve() != args.review.resolve():
        raise ValueError('HTML must sit beside images.csv for relative images')
    print(json.dumps(build(args.review,Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json'),
                          Path('scripts/templates/fresh_t2i_review.html'),args.output)))


if __name__ == '__main__': main()
