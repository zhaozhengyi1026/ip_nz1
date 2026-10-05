"""Reading-PDF layout evidence, not a semantic/numeric correctness certificate."""
import argparse
import hashlib
import json
import re
import unicodedata
from pathlib import Path
import fitz
from PIL import Image, ImageDraw


def normalize(value):
    return re.sub(r'\s+', '', unicodedata.normalize('NFKC', value)).casefold()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--pdf', type=Path, required=True)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    doc = fitz.open(args.pdf)
    headings = [re.sub(r'[`*]', '', line.lstrip('#').strip())
                for line in args.source.read_text(encoding='utf-8').splitlines()
                if re.match(r'^#{1,3} ', line)]
    normalized_headings = {normalize(value): value for value in headings}
    all_text = normalize('\n'.join(page.get_text() for page in doc))
    report = dict(pages=len(doc), images_per_page=[len(page.get_images()) for page in doc],
                  outside_page_text_blocks=[], isolated_final_heading_candidates=[],
                  missing_source_headings=[value for value in headings if normalize(value) not in all_text],
                  source_sha256=hashlib.sha256(args.source.read_bytes()).hexdigest(),
                  pdf_sha256=hashlib.sha256(args.pdf.read_bytes()).hexdigest(),
                  reading_preview_only=True, all_numerical_claims_verified=False)
    columns, width, height = 5, 240, 355
    contact = Image.new('RGB', (columns*width, ((len(doc)+columns-1)//columns)*height), 'white')
    draw = ImageDraw.Draw(contact)
    for index, page in enumerate(doc):
        blocks = page.get_text('blocks')
        for block in blocks:
            if block[0] < -1 or block[1] < -1 or block[2] > page.rect.width+1 or block[3] > page.rect.height+1:
                report['outside_page_text_blocks'].append(dict(page=index+1, bbox=list(block[:4])))
        if blocks and normalize(blocks[-1][4]) in normalized_headings:
            report['isolated_final_heading_candidates'].append(dict(page=index+1, heading=blocks[-1][4]))
        pixmap = page.get_pixmap(matrix=fitz.Matrix(1.3,1.3))
        pixmap.save(args.output / f'page-{index+1:02d}.png')
        image = Image.frombytes('RGB', (pixmap.width,pixmap.height), pixmap.samples)
        image.thumbnail((width-10,height-25))
        x, y = (index%columns)*width, (index//columns)*height
        contact.paste(image,(x+5,y+20))
        draw.text((x+5,y+3),str(index+1),fill='black')
    contact.save(args.output / 'all-pages.png')
    with (args.output/'receipt.json').open('x',encoding='utf-8') as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps(report))


if __name__ == '__main__':
    main()
