"""Freeze a label-free timing cohort, including unavailable atomic questions."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from atomic_claims import validate_claims,validate_questions


def select(rows,artifact,image_root,count=64):
    if len(rows)!=400 or any(r['split']!='replacement_development' for r in rows):
        raise ValueError('fixed 400-image development pool required')
    if len({r['sample_id'] for r in rows})!=400 or count not in (4,64):
        raise ValueError('invalid cohort scope')
    if artifact.get('schema_version')!=9:raise ValueError('fixed claim-question schema required')
    records=artifact['records'];failures=artifact['failures']
    by_group={r['prompt_group']:r for r in records}
    failure_map={r['prompt_group']:r for r in failures}
    if len(by_group)!=len(records) or len(failure_map)!=len(failures) or set(by_group)&set(failure_map):
        raise ValueError('question/failure identity collision')
    selected=[]
    keys=('id','source_text','claim','answer','type','visually_verifiable','invalid_reason')
    for row in sorted(rows,key=lambda r:r['sample_id'])[:count]:
        relative=Path(row['img_path'].replace('\\','/'))
        if relative.is_absolute() or '..' in relative.parts:raise ValueError('unsafe image path')
        raw=(image_root/relative).read_bytes()
        item={k:row[k] for k in ('sample_id','prompt_group','prompt','generator','img_path')}
        item['image_sha256']=hashlib.sha256(raw).hexdigest()
        group=row['prompt_group']
        if group in by_group:
            record=by_group[group]
            if record['prompt']!=row['prompt']:raise ValueError('question prompt mismatch')
            claims=validate_claims(row['prompt'],{'claims':[{k:c[k] for k in keys} for c in record['claims']]})
            questions=validate_questions({'questions':[{k:q[k] for k in ('claim_id','question')}
                                                      for q in record['questions']]},claims)
            if questions!=record['questions']:raise ValueError('question metadata mismatch')
            item.update(atomic_available=True,questions=questions,atomic_failure=None)
        elif group in failure_map:
            failure=failure_map[group]
            if failure['prompt']!=row['prompt']:raise ValueError('failure prompt mismatch')
            item.update(atomic_available=False,questions=[],atomic_failure=failure)
        else:raise ValueError('selected group absent from frozen question/failure artifact')
        selected.append(item)
    return selected


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    manifest=Path('research/artifacts/evalmuse_replacement_development_400_manifest.csv')
    questions_path=Path('research/artifacts/qwen3vl-atomic-claim-questions-replacement-final.json')
    with manifest.open(encoding='utf-8-sig',newline='') as handle:rows=list(csv.DictReader(handle))
    cohort=select(rows,json.loads(questions_path.read_text(encoding='utf-8')),
                  Path('data/evalmuse_replacement_400/images'))
    result=dict(status='post_reveal_exploratory_incremental_inference_timing_cohort',
        selection_rule='first 64 sorted replacement development sample IDs; no score/label selection',
        human_labels_read=False,semantic_question_correctness_certified=False,
        cached_question_generation_cost_measured=False,matched_gpu_cost_experiment_complete=False,
        manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
        questions_sha256=hashlib.sha256(questions_path.read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        samples=cohort,images=len(cohort),prompt_groups=len({r['prompt_group'] for r in cohort}),
        atomic_unavailable_images=sum(not r['atomic_available'] for r in cohort),
        planned_atomic_calls=sum(len(r['questions']) for r in cohort))
    with args.output.open('x',encoding='utf-8') as handle:json.dump(result,handle,indent=2)
    print(json.dumps({k:v for k,v in result.items() if k!='samples'}))


if __name__=='__main__':main()
