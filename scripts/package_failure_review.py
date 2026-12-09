"""Package the existing review UI and exactly its images for offline sharing."""
import argparse
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlparse
from zipfile import ZIP_DEFLATED, ZipFile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    source = args.source.resolve()
    output = args.output.resolve()
    if not output.is_relative_to(root / 'Temp') or output.exists():
        raise ValueError('Use a new output directory under project Temp')
    original = source.read_text(encoding='utf-8')
    match = re.search(r'const CASES=(\[.*?\]); const KEY=', original, re.S)
    if not match:
        raise ValueError('Cannot locate the existing case payload')
    cases = json.loads(match.group(1))
    if len(cases) != 64 or len({c['sample_id'] for c in cases}) != 64:
        raise ValueError('Expected 64 unique cases')
    inputs = []
    blank_fields = ('primary_category', 'secondary_categories', 'severity', 'locality',
                    'pixel_verifiable', 'blind_visual_note', 'revealed_mechanistic_note', 'reviewer_id')
    for n, case in enumerate(cases, 1):
        if any(case.get(field) for field in blank_fields):
            raise ValueError('Case payload already contains reviewer answers')
        uri = urlparse(case['image_uri'])
        if uri.scheme != 'file' or uri.netloc:
            raise ValueError('Unexpected image location')
        path = Path(unquote(uri.path).lstrip('/')).resolve()
        if not path.is_relative_to(root / 'data') or not path.is_file():
            raise ValueError('Missing image or image outside project data')
        target = f'images/{n:02d}{path.suffix.lower()}'
        case['image_uri'] = target
        inputs.append((path, target))
    payload = json.dumps(cases, ensure_ascii=False).replace('</', '<\\/')
    page = original[:match.start(1)] + payload + original[match.end(1):]
    page = page.replace("'t2i-failure-review-'+CASES.length", "'t2i-shared-review-" + output.name + "-'+CASES.length")
    page = page.replace("'failure-review-display-language'", "'shared-failure-review-display-language'")
    page = page.replace("||'en',busy=false", "||'zh',busy=false")
    if 'file:///' in page or re.search(r'(?:https?://|(?:src|href)=[\"\']https?://)', page):
        raise ValueError('Packaged page still references absolute or network resources')
    instructions = '''图片审查包（64张）

1. 先把整个ZIP解压到一个固定文件夹。不要在压缩包内部直接打开页面。
2. 双击 index.html，用Chrome或Edge打开。无需安装程序或联网。
   index.html必须与images文件夹放在一起，不要单独移动页面。
3. 第一张填写一个审阅编号，例如reviewer02。每位审查人使用不同编号。
   编号后续会复用。界面默认中文；右上角可以切换英文，导出CSV保持英文字段和值。
4. 每张先看提示词和图片，独立判断最大的错误；没有明显错误就选“无明显错误”。
   填写页面要求的项目，再点击“保存我的判断，再显示机器评分”。
   看完评分后，判断参考评分是否合理，然后保存并查看下一张。
5. 刷新和重新打开通常会恢复进度；请一直使用同一台电脑、同一浏览器和同一路径。
   不要用无痕模式，不要清除浏览器数据。建议每审查一部分就导出一次CSV备份。
   导出CSV是结果备份，当前页面没有CSV导入功能。
6. 完成64张后点击“导出结果”。下载文件名：
   failure_review_annotations_hidden_labels.csv
   将文件改名为“failure_review_reviewer02.csv”（换成自己的编号），发回项目负责人。
   如浏览器询问是否允许下载，请允许。不要用Excel编辑或重新保存原CSV。
7. “清空重来”会清空这台浏览器保存的本包回答，慎用。

这个包包含图片、提示词以及原页面的机器/参考评分；评分在完成第一步独立判断后显示。
包中没有其他审查人的答案。请独立完成，不先查看别人结果。
如果图片显示不出来，检查是否完整解压以及images文件夹是否仍在index.html旁边。
'''
    output.mkdir(parents=True)
    archive = output / 'failure-review-64-offline.zip'
    hashes = {}
    with ZipFile(archive, 'x', compression=ZIP_DEFLATED, compresslevel=6) as package:
        for name, data in [('index.html', page.encode('utf-8')), ('START-HERE.txt', instructions.encode('utf-8-sig'))]:
            package.writestr(name, data)
            hashes[name] = hashlib.sha256(data).hexdigest()
        for path, name in inputs:
            data = path.read_bytes()
            package.writestr(name, data)
            hashes[name] = hashlib.sha256(data).hexdigest()
    with ZipFile(archive) as package:
        if package.testzip() is not None or set(package.namelist()) != set(hashes):
            raise ValueError('Archive integrity or member set mismatch')
        for name, digest in hashes.items():
            if hashlib.sha256(package.read(name)).hexdigest() != digest:
                raise ValueError('Archive content mismatch')
    for n, block in enumerate(re.findall(r'<script[^>]*>(.*?)</script>', page, re.S), 1):
        (output / f'ui-script-{n}.js').write_text(block, encoding='utf-8')
    receipt = dict(cases=len(cases), images=len(inputs), archive_bytes=archive.stat().st_size,
                   source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
                   archive_sha256=hashlib.sha256(archive.read_bytes()).hexdigest(),
                   members_sha256=hashes, existing_answers_included=False,
                   offline_relative_images=True, display_language='zh', csv_schema_unchanged=True)
    (output / 'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    print(json.dumps({k: v for k, v in receipt.items() if k != 'members_sha256'}))
    print(str(archive))


if __name__ == '__main__':
    main()
