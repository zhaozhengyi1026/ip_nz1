"""Validate a single review export and report completeness without machine scores."""
import argparse
import csv
import hashlib
import json
from datetime import datetime
from pathlib import Path

DATASET='fresh-t2i-48-20261004'
RUBRIC_SHA='b199b6b9681b9e46f9961ee710be29570cab8dbd09808353d97032bbabd6d3db'


def validate(rows, image_rows, rubric):
    prompts={p['prompt_id']:p for p in rubric['prompts']}
    if len(image_rows)!=48 or {r['image_id'] for r in image_rows}!={f'r{i:03d}' for i in range(1,49)}:
        raise ValueError('public image grid mismatch')
    expected={(r['image_id'],c['criterion_id']) for r in image_rows for c in prompts[r['prompt_id']]['criteria']}
    observed=[(r['image_id'],r['criterion_id']) for r in rows]
    if len(rows)!=len(expected) or set(observed)!=expected:
        raise ValueError('missing, duplicate or unexpected annotation identities')
    reviewers={r['reviewer_id'].strip() for r in rows}
    if len(reviewers)!=1 or '' in reviewers: raise ValueError('one nonempty reviewer per independent export required')
    reviewer=next(iter(reviewers))
    if reviewer in ('browser_test_only','storage_blocked_test'):
        raise ValueError('browser test export is not human annotation')
    counts=dict.fromkeys(('yes','no','uncertain','unanswered'),0)
    times=0
    by_image={r['image_id']:[] for r in image_rows}
    for row in rows:
        if row['dataset_id']!=DATASET or row['rubric_sha256']!=RUBRIC_SHA:
            raise ValueError('dataset or fixed rubric mismatch')
        answer=row['answer']
        if answer not in ('yes','no','uncertain',''): raise ValueError('unknown answer value')
        counts[answer or 'unanswered']+=1
        stamp=row.get('answered_at_utc','')
        if stamp:
            if not answer or not stamp.endswith('Z'): raise ValueError('invalid answer time scope')
            parsed=datetime.fromisoformat(stamp[:-1]+'+00:00')
            if parsed.utcoffset().total_seconds()!=0: raise ValueError('answer time must be UTC')
            times+=1
        by_image[row['image_id']].append(answer)
    image_summaries=[]
    for image,answers in by_image.items():
        k=len(answers);y=answers.count('yes');u=answers.count('uncertain');missing=answers.count('')
        image_summaries.append(dict(image_id=image,requirements=k,yes=y,no=answers.count('no'),
            uncertain=u,unanswered=missing,complete=missing==0,
            descriptive_satisfaction_lower=y/k if missing==0 else None,
            descriptive_satisfaction_upper=(y+u)/k if missing==0 else None))
    return dict(dataset_id=DATASET,reviewer_id=reviewer,observations=len(rows),answer_counts=counts,
        completed_images=sum(r['complete'] for r in image_summaries),
        complete_export=counts['unanswered']==0,recorded_answer_times=times,
        images=image_summaries,machine_scores_read=False,model_identities_read=False,
        bounds_are_confidence_intervals=False,independent_human_agreement_measured=False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--annotations',type=Path,required=True)
    parser.add_argument('--review',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    rubric_path=Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json')
    if hashlib.sha256(rubric_path.read_bytes()).hexdigest()!=RUBRIC_SHA: raise ValueError('rubric changed')
    def read(path):
        with path.open(encoding='utf-8-sig',newline='') as handle: return list(csv.DictReader(handle))
    result=validate(read(args.annotations),read(args.review/'images.csv'),
                    json.loads(rubric_path.read_text(encoding='utf-8')))
    result['annotations_sha256']=hashlib.sha256(args.annotations.read_bytes()).hexdigest()
    result['public_image_csv_sha256']=hashlib.sha256((args.review/'images.csv').read_bytes()).hexdigest()
    result['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open('x',encoding='utf-8') as handle: json.dump(result,handle,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='images'},ensure_ascii=False))


if __name__=='__main__':main()
