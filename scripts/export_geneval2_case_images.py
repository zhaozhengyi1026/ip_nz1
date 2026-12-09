"""Copy selected GenEval2 case images into a dated, auditable folder."""
from pathlib import Path
import argparse
import hashlib
import json
import shutil


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path.cwd()
    out = args.output.resolve()
    if not out.is_relative_to((root / 'Temp/runs/20261122').resolve()):
        raise ValueError('Output must be a new dated project run directory')
    out.mkdir(parents=True, exist_ok=False)
    manifest = json.loads((root/'Temp/runs/20261107/geneval2-earlier-judge-stage-220904/inputs/manifest-128.json').read_text(encoding='utf-8'))
    rows = {r['sample_id']: r for r in json.loads((root/'Temp/runs/20261107/geneval2-earlier-judge-stage-220904/results/private-matched-rows.json').read_text(encoding='utf-8'))}
    ids = ['qwen_image-ge2-0299','qwen_image-ge2-0034','qwen_image-ge2-0051','sdxl-ge2-0143','qwen_image-ge2-0434','qwen_image-ge2-0676']
    entries = []
    for sid in ids:
        record = next(x for x in manifest if x['sample_id'] == sid)
        source = root / record['image_path']
        destination = out / f'{sid}.png'
        shutil.copy2(source, destination)
        digest = hashlib.sha256(destination.read_bytes()).hexdigest()
        if digest != record['image_sha256']:
            raise ValueError(f'Image hash mismatch for {sid}')
        row = rows[sid]
        entries.append({'file': destination.name, 'sample_id': sid, 'prompt_id': record['prompt_id'],
            'sha256': digest, 'human_all_atoms_pass': bool(row['label']),
            'human_atoms_pass': sum(row['human_atoms']), 'human_atoms_total': len(row['human_atoms']),
            'judges': {key: {'whole_vqa': value['vqascore'], 'whole_yes': value['vqascore'] >= .5,
                'gm': value['soft_tifa_gm'], 'hard_atoms_pass': sum(row['hard_atoms'][key]),
                'hard_atoms_total': len(row['hard_atoms'][key])} for key, value in row['scores'].items()}})
    (out/'case-index.json').write_text(json.dumps({'scope':'selected local review examples','images':entries}, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    lines = ['# Selected GenEval2 images', '', 'Six selected images copied from the existing local generation run. Source files remain unchanged.', '',
        '| Image | Human all-atoms | Earlier Judge: whole / atoms / GM | Newer Judge: whole / atoms / GM |',
        '|---|---|---|---|']
    for e in entries:
        a=e['judges']['earlier_qwen25_7b']; b=e['judges']['recent_qwen3_8b']
        lines.append(f"| `{e['file']}` | {'Yes' if e['human_all_atoms_pass'] else 'No'} ({e['human_atoms_pass']}/{e['human_atoms_total']}) | {'Yes' if a['whole_yes'] else 'No'} ({a['whole_vqa']:.3f}) / {a['hard_atoms_pass']}/{a['hard_atoms_total']} / {a['gm']:.3f} | {'Yes' if b['whole_yes'] else 'No'} ({b['whole_vqa']:.3f}) / {b['hard_atoms_pass']}/{b['hard_atoms_total']} / {b['gm']:.3f} |")
    (out/'README.md').write_text('\n'.join(lines)+'\n', encoding='utf-8')
    if len(list(out.glob('*.png'))) != 6:
        raise ValueError('Expected six uniquely named images')
    print(json.dumps({'copied':len(entries),'directory':str(out),'hashes_verified':True,
        'filenames':[x['file'] for x in entries]}, ensure_ascii=False))


if __name__ == '__main__':
    main()
