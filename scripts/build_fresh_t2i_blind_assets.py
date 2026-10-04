"""Make image/CSV review assets with model/seed mapping outside shared folder."""
import argparse
import csv
import hashlib
import json
import random
import shutil
from pathlib import Path
try:
    from scripts.check_fresh_t2i_panel import validate
except ModuleNotFoundError:
    from check_fresh_t2i_panel import validate


def main():
    parser = argparse.ArgumentParser()
    for name in ('panel','flux','ming','output'): parser.add_argument('--'+name,type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    panel = json.loads(args.panel.read_text(encoding='utf-8'))
    digest = hashlib.sha256(args.panel.read_bytes()).hexdigest()
    items = []
    for channel,run in (('flux2',args.flux),('ming',args.ming)):
        receipt = json.loads((run/'receipt.json').read_text(encoding='utf-8'))
        if receipt['panel_sha256']!=digest: raise ValueError('panel mismatch')
        rows = [json.loads(line) for line in (run/'results.jsonl').read_text(encoding='utf-8').splitlines()]
        summary = validate(panel,receipt,rows,run,channel)
        if summary['failed_attempts']:
            raise ValueError('generation failures require explicit missing-image review design; no silent exclusion')
        for row in sorted(rows,key=lambda r:(r['prompt_id'],r['seed'])):
            items.append(dict(channel=channel,run=run,row=row,model=receipt['model'],revision=receipt['revision']))
    if len(items)!=48: raise ValueError('expected paired 48-image grid')
    random.Random(6910).shuffle(items)
    shared = args.output/'review'
    images = shared/'images'
    images.mkdir(parents=True)
    public, private = [], []
    for index,item in enumerate(items,1):
        image_id = f'r{index:03d}'
        row = item['row']
        filename = f'{image_id}.png'
        shutil.copyfile(item['run']/row['image_file'],images/filename)
        public.append(dict(image_id=image_id,prompt_id=row['prompt_id'],prompt=row['prompt'],
                           image_file='images/'+filename,image_sha256=row['image_sha256']))
        private.append(dict(image_id=image_id,model=item['model'],revision=item['revision'],
                            seed=row['seed'],source_file=row['image_file'],channel=item['channel']))
    for path,rows in ((shared/'images.csv',public),(args.output/'PRIVATE_identity_map.csv',private)):
        with path.open('x',encoding='utf-8-sig',newline='') as handle:
            writer = csv.DictWriter(handle,fieldnames=list(rows[0]))
            writer.writeheader();writer.writerows(rows)
    (shared/'README.txt').write_text('Share only this review folder. Model identities and seeds are deliberately absent.\n'
        'CSV/image assets only: a user-friendly annotation UI and frozen item-level rubric are still required.\n',encoding='utf-8')
    (args.output/'receipt.json').write_text(json.dumps(dict(images=48,panel_sha256=digest,
        order_seed=6910,private_mapping_outside_review=True,human_labels_available=False),indent=2),encoding='utf-8')
    print(json.dumps(dict(images=48,review_folder=str(shared),human_labels_available=False)))


if __name__ == '__main__': main()
