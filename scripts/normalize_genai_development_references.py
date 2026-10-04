"""Normalize fixed development 3-rater references to private image-level labels."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--records',type=Path,required=True)
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--receipt',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists() or args.receipt.exists():raise FileExistsError('refusing overwrite')
    if not args.output.resolve().is_relative_to(Path('data/human_reviews').resolve()):raise ValueError('private output required')
    plan=json.loads(Path('research/artifacts/genai_development_input_plan_2026-10-04.json').read_text(encoding='utf-8'))
    if hashlib.sha256(args.manifest.read_bytes()).hexdigest()!=plan['manifest_sha256']:raise ValueError('changed manifest')
    records=json.loads(args.records.read_text(encoding='utf-8'))
    with args.manifest.open(encoding='utf-8',newline='') as handle:rows=list(csv.DictReader(handle))
    if set(records)!={r['prompt_group'] for r in rows}:raise ValueError('development membership mismatch')
    output=[]
    for row in rows:
        record=records[row['prompt_group']]
        if record['prompt']!=row['prompt'] or set(record['models'])!=set(plan['models']):raise ValueError('identity/model mismatch')
        values=record['models'][row['generator']]
        if not isinstance(values,list) or len(values)!=3 or any(isinstance(v,bool) or not isinstance(v,(int,float)) or not math.isfinite(v) or not 1<=v<=5 for v in values):
            raise ValueError('expected three finite 1-5 ratings')
        mean=math.fsum(values)/3
        output.append(dict(sample_id=row['sample_id'],prompt_group=row['prompt_group'],generator=row['generator'],
                           human_score_01=(mean-1)/4,human_score_1_5=mean,rater_count=3,
                           rater_min=min(values),rater_max=max(values)))
    with args.output.open('x',encoding='utf-8',newline='') as handle:
        writer=csv.DictWriter(handle,fieldnames=list(output[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(output)
    report=dict(status='fixed_development_reference_normalization',rows=len(output),prompt_groups=len(records),
                rating_values=3*len(output),mapping='(mean of three 1-5 ratings - 1) / 4',
                reserve_labels_decoded=False,models=plan['models'],invalid_or_missing_rows=0,
                input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (args.records,args.manifest)},
                private_labels_sha256=hashlib.sha256(args.output.read_bytes()).hexdigest(),
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with args.receipt.open('x',encoding='utf-8',newline='\n') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(report))


if __name__=='__main__':main()
