"""Decode only frozen development records, lexically skip all reserve records."""
import argparse
import hashlib
import json
import urllib.request
from collections import Counter
from pathlib import Path
from project_genai_prompts import URL


def selected_records(text, selected):
    decoder=json.JSONDecoder();pos=0;records={};seen=set();skipped=0
    def space():
        nonlocal pos
        while pos<len(text) and text[pos].isspace():pos+=1
    def token(char):
        nonlocal pos
        space()
        if pos>=len(text) or text[pos]!=char:raise ValueError('invalid structure')
        pos+=1
    token('{')
    while True:
        space()
        if text[pos]=='}':pos+=1;break
        if text[pos]!='"':raise ValueError('invalid index')
        identity,pos=decoder.raw_decode(text,pos)
        if identity in seen:raise ValueError('duplicate index')
        seen.add(identity);token(':');space()
        if identity in selected:
            record,pos=decoder.raw_decode(text,pos)
            records[identity]=record
        else:
            if text[pos]!='{':raise ValueError('reserve record must be object')
            depth=0;quoted=escaped=False
            while pos<len(text):
                char=text[pos];pos+=1
                if quoted:
                    if escaped:escaped=False
                    elif char=='\\':escaped=True
                    elif char=='"':quoted=False
                elif char=='"':quoted=True
                elif char in '[{':depth+=1
                elif char in ']}':
                    depth-=1
                    if depth==0:break
            if depth or quoted:raise ValueError('incomplete reserve record')
            skipped+=1
        space()
        if text[pos]==',':pos+=1
        elif text[pos]!='}':raise ValueError('invalid delimiter')
    space()
    if pos!=len(text) or set(records)!=set(selected):raise ValueError('incomplete source')
    return records,skipped


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True,help='private development records')
    parser.add_argument('--receipt',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists() or args.receipt.exists():raise FileExistsError('refusing overwrite')
    if args.output.resolve().is_relative_to(Path('data/human_reviews').resolve()) is False:
        raise ValueError('private reference output must be under data/human_reviews')
    freeze_path=Path('research/artifacts/genai_prompt_split_freeze_2026-10-04.json')
    freeze=json.loads(freeze_path.read_text(encoding='utf-8'))
    selected={k for c in freeze['development_components'] for k in c}
    with urllib.request.urlopen(URL,timeout=30) as response:raw=response.read(4_000_001)
    if hashlib.sha256(raw).hexdigest()!=freeze['raw_response_sha256']:raise ValueError('source changed')
    records,skipped=selected_records(raw.decode('utf-8'),selected)
    shapes=Counter()
    for record in records.values():
        if not isinstance(record,dict) or not isinstance(record.get('models'),dict):raise ValueError('missing model ratings')
        for value in record['models'].values():shapes[type(value).__name__]+=1
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf-8',newline='\n') as handle:json.dump(records,handle,indent=2)
    report=dict(status='development_reference_projection_shape_audit_not_normalized_labels',
                selected_groups=len(records),reserve_records_skipped=skipped,reserve_rating_values_decoded=False,
                development_rating_values_decoded=True,raw_response_saved=False,response_contains_rating_bytes=True,
                rating_field_types=dict(shapes),source_url=URL,raw_response_sha256=hashlib.sha256(raw).hexdigest(),
                private_projection_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                membership_freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with args.receipt.open('x',encoding='utf-8',newline='\n') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(report))


if __name__=='__main__':main()
