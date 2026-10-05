"""Allowlisted public aggregates only; never export reviewer or image answers."""
import argparse
import hashlib
import json
from pathlib import Path


def aggregate(summary, paired):
    if not summary['complete_export'] or summary['clusters']!=12:
        raise ValueError('complete fixed panel required')
    if paired['status']!='post_result_single_reviewer_exploratory':
        raise ValueError('explicit exploratory analysis required')
    images=summary['images']
    if len(images)!=48:raise ValueError('fixed image count required')
    answers={name:sum(r[name] for r in images) for name in ('yes','no','uncertain','unanswered')}
    if sum(answers.values())!=336 or answers['unanswered']!=0:
        raise ValueError('complete fixed answer count required')
    human_fields=('images','completed_images','yes','no','uncertain','unanswered',
                  'image_equal_weight_lower','image_equal_weight_upper')
    keep=lambda r:{key:r[key] for key in human_fields}
    judges={}
    for name,result in summary['judges'].items():
        rows=result['images']
        keys=('certain_compared','mismatches','human_uncertain','human_unanswered','machine_undefined',
              'low_binary_mass','non_binary_generated_answer')
        counts=lambda ids:{key:sum(rows[i][key] for i in ids) for key in keys}
        judges[name]=dict(overall=counts(rows),categories={category:counts([r['image_id'] for r in images if r['category']==category])
                            for category in summary['categories']},source_sha256=result['source_sha256'])
    pair_fields=('status','replicates','seed','uncertain_answers_excluded_from_certain_comparison_not_imputed',
                 'fixed_predictions_not_reselected','multiple_testing_adjusted','population_model_ranking_claimed',
                 'input_sha256','source_sha256')
    cell_fields=('qwen_prompt_equal_mismatch','gemma_prompt_equal_mismatch','difference_qwen_minus_gemma',
                 'ci95_low','ci95_high','prompts_with_difference','clusters')
    public_pair={key:paired[key] for key in pair_fields}
    public_pair['results']={scope:{key:paired['results'][scope][key] for key in cell_fields}
                            for scope in ('all','flux2','ming')}
    hash_fields=('annotations','image_csv','mapping','rubric','panel')
    input_hashes={key:summary['input_sha256'][key] for key in hash_fields}
    for value in input_hashes.values():
        if not isinstance(value,str) or len(value)!=64 or any(c not in '0123456789abcdef' for c in value):
            raise ValueError('input provenance must be a SHA256, not private content')
    return dict(status='single_reviewer_exploratory_public_aggregate',images=48,prompt_clusters=12,
                answers=answers,human_by_generator={k:keep(v) for k,v in summary['models'].items()},
                human_by_prompt_category={k:{c:keep(v) for c,v in groups.items()} for k,groups in summary['categories'].items()},
                judges=judges,paired=public_pair,input_sha256=input_hashes,
                no_reviewer_ids_or_image_annotations=True,category_is_prompt_category_not_error_taxonomy=True,
                bounds_are_confidence_intervals=False,population_model_ranking_claimed=False)


def main():
    parser=argparse.ArgumentParser()
    for name in ('summary','paired','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    summary=json.loads(args.summary.read_text(encoding='utf-8'));paired=json.loads(args.paired.read_text(encoding='utf-8'))
    if paired['input_sha256']!=sha(args.summary):raise ValueError('paired input does not match human summary')
    output=aggregate(summary,paired)
    output['source_sha256']=sha(Path(__file__))
    output['private_summary_sha256']=sha(args.summary)
    with args.output.open('x',encoding='utf-8',newline='\n') as handle:json.dump(output,handle,indent=2)
    print('Published allowlisted aggregate; no per-image answers or reviewer identity')


if __name__=='__main__':main()
