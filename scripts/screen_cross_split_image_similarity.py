"""Label-free cross-split64-bit horizontal dHash screening, not certification."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from PIL import Image, ImageOps
from validate_image_manifest import safe_path

ROOT=Path(__file__).resolve().parents[1]


def dhash(image):
    gray=ImageOps.exif_transpose(image).convert('L').resize((9,8),Image.Resampling.LANCZOS)
    pixels=list(gray.getdata())
    value=0
    for y in range(8):
        for x in range(8):
            value=(value<<1)|int(pixels[y*9+x]>pixels[y*9+x+1])
    return value


def candidates(development,test,threshold):
    return [dict(development=a['sample_id'],test=b['sample_id'],hamming_distance=(a['hash']^b['hash']).bit_count())
            for a in development for b in test if (a['hash']^b['hash']).bit_count()<=threshold]


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--output',type=Path,required=True)
    args=p.parse_args()
    if args.output.exists():
        raise FileExistsError('refusing to overwrite prior screening')
    records={}
    sources={}
    payload_inventory=[]
    for split,name,directory in [('development','evalmuse_replacement_development_400_manifest.csv','evalmuse_replacement_400'),
                                 ('test','evalmuse_test_2600_manifest.csv','evalmuse_test_2600')]:
        manifest=ROOT/'research/artifacts'/name
        sources[name]=hashlib.sha256(manifest.read_bytes()).hexdigest()
        with manifest.open(encoding='utf-8',newline='') as handle:
            rows=list(csv.DictReader(handle))
        if len({r['sample_id'] for r in rows})!=len(rows):
            raise ValueError('duplicate sample IDs')
        records[split]=[]
        for index,row in enumerate(rows):
            path=safe_path(ROOT/'data'/directory/'images',row['img_path'])
            payload=path.read_bytes()
            with Image.open(path) as image:
                image.load()
                value=dhash(image)
            records[split].append(dict(sample_id=row['sample_id'],hash=value))
            payload_inventory.append(dict(split=split,sample_id=row['sample_id'],sha256=hashlib.sha256(payload).hexdigest(),dhash=f'{value:016x}'))
            if (index+1)%200==0:
                print(json.dumps(dict(split=split,decoded=index+1,total=len(rows))),flush=True)
    hits=candidates(records['development'],records['test'],4)
    receipt=dict(analysis_status='post_reveal_label_free_perceptual_candidate_screen',human_labels_read=False,split_modified=False,
                 image_counts={k:len(v) for k,v in records.items()},cross_split_pairs_examined=len(records['development'])*len(records['test']),
                 method='EXIF-transpose; grayscale; LANCZOS9x8;64horizontal left>right comparisons in row order',
                 hamming_threshold=4,candidate_pairs=hits,source_sha256=sources,
                 image_payload_and_hash_inventory_sha256=hashlib.sha256(json.dumps(payload_inventory,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
                 implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                 limitation='Candidate screening only: collisions/false positives and missed perceptual matches are possible; no crop/rotation/semantic certification; no original isolation repair.')
    with args.output.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2)
    print(json.dumps(dict(valid=True,image_counts=receipt['image_counts'],candidate_pairs=len(hits),cross_split_pairs_examined=receipt['cross_split_pairs_examined'])))


if __name__=='__main__':
    main()
