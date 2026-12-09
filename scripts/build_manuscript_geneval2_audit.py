"""Build the English manuscript using installed Pandoc, Chrome, and PyMuPDF.

All intermediate files and the browser profile stay in a fresh project Temp run.
This produces a reading manuscript, not a venue-specific submission template.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    output = args.output.resolve()
    if not output.is_relative_to(Path('Temp').resolve()):
        raise ValueError('Use a new directory inside project Temp')
    output.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, TEMP=str(output), TMP=str(output))
    source = Path('research/manuscript_geneval2_audit_2026-11-08.md')
    css = Path('research/manuscript_geneval2_audit_2026-11-08.css')
    subprocess.run(['pandoc', str(source), '--from=markdown+tex_math_single_backslash',
        '--mathml', '--standalone', '--embed-resources', '--resource-path=research',
        '--css='+str(css), '--output='+str(output/'manuscript.html')], env=env, check=True)
    subprocess.run(['node', 'scripts/render_manuscript_preview.mjs',
        str(output/'manuscript.html'), str(output/'browser')], env=env, check=True)
    import fitz
    doc = fitz.open(output/'browser/reading.pdf')
    for i, page in enumerate(doc):
        if i:
            page.insert_text((48, 26), 'Human Alignment and Budgeted Auditing in T2I Evaluation',
                fontname='helv', fontsize=7, color=(.35,.4,.44))
        page.insert_text((48, page.rect.height-24), 'Research manuscript | 8 November 2026',
            fontname='helv', fontsize=7, color=(.35,.4,.44))
        page.insert_textbox(fitz.Rect(page.rect.width-115, page.rect.height-31,
            page.rect.width-48, page.rect.height-12), f'{i+1} / {len(doc)}',
            fontname='helv', fontsize=7, align=2, color=(.35,.4,.44))
    metadata = doc.metadata
    metadata.update({'title':'Human Alignment and Budgeted Auditing in Text-to-Image Evaluation',
        'author':'Zhengyi Zhao', 'subject':'Independent GenEval2 reproduction and audit limits',
        'keywords':'GenEval2, benchmark drift, human auditing, Soft-TIFA'})
    doc.set_metadata(metadata)
    doc.save(output/'manuscript.pdf', garbage=3, deflate=True)
    pages = len(doc)
    doc.close()
    subprocess.run(['python', 'scripts/check_manuscript_pdf_layout.py', '--pdf',
        str(output/'manuscript.pdf'), '--source', str(source), '--output',str(output/'layout')],
        env=env, check=True)
    receipt = json.loads((output/'layout/receipt.json').read_text(encoding='utf-8'))
    if receipt['outside_page_text_blocks'] or receipt['missing_source_headings']:
        raise ValueError('PDF failed structural layout checks')
    receipt.update({'css_sha256':hashlib.sha256(css.read_bytes()).hexdigest(),
        'build_script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'new_packages_installed':False,'visual_review_still_required':True})
    (output/'build-receipt.json').write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'pages':pages,'output':str(output/'manuscript.pdf')}))


if __name__=='__main__':
    main()
