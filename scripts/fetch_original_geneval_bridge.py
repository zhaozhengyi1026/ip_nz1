"""Fetch the preselected twelve historical bridge images at a pinned public dataset revision.

No quality/score selection, annotation conversion, model install or GPU work.
"""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import io
import json
from pathlib import Path
import re
import urllib.request
from PIL import Image

REPO='djghosh/aigen-images'
REVISION='b8eba458cfe395259bb815d416d067ae71cad1c6'

def sha(b):return hashlib.sha256(b).hexdigest()
def fetch(url,limit):
    with urllib.request.urlopen(url,timeout=45) as r:
        body=r.read(limit+1)
        if len(body)>limit:raise ValueError('download exceeds size bound')
        return body

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for key in ['design','expected-design-sha256','output','receipt-output']:p.add_argument('--'+key,required=True)
    p.add_argument('--subset',choices=['bridge','remainder'],default='bridge')
    a=p.parse_args();design=Path(a.design);raw=design.read_bytes()
    if sha(raw)!=a.expected_design_sha256:raise ValueError('frozen design checksum mismatch')
    output=Path(a.output);receipt=Path(a.receipt_output)
    if not output.resolve().is_relative_to(Path('data').resolve()):raise ValueError('raw images must be under project data')
    if not receipt.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('private receipt must be under project Temp')
    if output.exists() or receipt.exists():raise FileExistsError('fresh output and receipt required')
    document=json.loads(raw);assets=[r for r in document['historical_assets'] if r['bridge_subset']==(a.subset=='bridge')]
    expected_prompts=6 if a.subset=='bridge' else 18
    assert len(assets)==2*expected_prompts and len({r['prompt_id'] for r in assets})==expected_prompts
    assert all(sum(r['prompt_id']==p for r in assets)==2 for p in {r['prompt_id'] for r in assets})
    assert {r['source'] for r in assets}=={'sdv2_historical','if_xl_historical'}
    metadata={};tasks=[]
    prefix='https://huggingface.co/datasets/'+REPO+'/resolve/main/'
    for row in assets:
        if not row['source_image_url'].startswith(prefix):raise ValueError('unexpected historical repository URL')
        path=row['source_image_url'][len(prefix):]
        if not re.fullmatch(r'images/(sdv2|if-xl)/[0-9]{5}/samples/[0-9]{5}\.png',path):raise ValueError('unsafe or unexpected image path')
        parent=path.rsplit('/',1)[0]
        if parent not in metadata:
            body=fetch('https://huggingface.co/api/datasets/'+REPO+'/tree/'+REVISION+'/'+parent,1000000)
            metadata[parent]=json.loads(body)
        matches=[m for m in metadata[parent] if m.get('path')==path and m['type']=='file']
        if len(matches)!=1 or 'lfs' not in matches[0]:raise ValueError('exact LFS image identity required')
        entry=matches[0]
        assert re.fullmatch('[0-9a-f]{64}',entry['lfs']['oid'])
        tasks.append((row,path,entry))
    output.mkdir(parents=True,exist_ok=False)
    def download(task):
        row,path,entry=task
        url='https://huggingface.co/datasets/'+REPO+'/resolve/'+REVISION+'/'+path
        body=fetch(url,16000000)
        if len(body)!=entry['size'] or sha(body)!=entry['lfs']['oid']:raise ValueError('image size or LFS checksum mismatch: '+path)
        with Image.open(io.BytesIO(body)) as image:
            image.verify()
            if image.format!='PNG':raise ValueError('historical input is not PNG')
        with Image.open(io.BytesIO(body)) as image:size=list(image.size)
        name=row['source']+'-'+row['prompt_id']+'-image-'+row['historical_image_id']+'.png'
        with (output/name).open('xb') as f:f.write(body)
        return {**row,'state':'downloaded_verified','image_sha256':sha(body),'image_bytes':len(body),'image_size':size,
                'dataset_revision':REVISION,'pinned_source_url':url,'local_path':str(output/name)}
    with ThreadPoolExecutor(max_workers=4) as pool:completed=list(pool.map(download,tasks))
    result={'kind':'historical_bridge_image_acquisition_not_new_labels_or_scores','passed':True,
            'repo':REPO,'revision':REVISION,'design_sha256':sha(raw),'subset':a.subset,'images':completed,
            'selection_changed':False,'historical_quality_converted':False,'human_labels_created':0,
            'does_not_prove_unchanged_since_original_collection':True,'source_tree_metadata':metadata}
    with receipt.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(json.dumps({'images':len(completed),'bytes':sum(r['image_bytes'] for r in completed),'revision':REVISION,'output':str(output)}))

if __name__=='__main__':main()
