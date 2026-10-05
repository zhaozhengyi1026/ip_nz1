"""Private human summaries with optional frozen-judge descriptive comparison."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from check_fresh_t2i_annotations import validate, RUBRIC_SHA
from check_fresh_t2i_vlm_scores import validate as validate_scores


def compare_judge(rows, image_rows, mapping, rubric, scores):
    validate_scores(rubric, scores)
    images={r['image_id']:r for r in image_rows}
    identities={r['image_id']:r for r in mapping}
    machine={(r['channel'],r['prompt_id'],int(r['seed']),r['criterion_id']):r for r in scores}
    result={image:dict(certain_compared=0,mismatches=0,human_uncertain=0,human_unanswered=0,
                       machine_undefined=0,low_binary_mass=0,non_binary_generated_answer=0)
            for image in images}
    for row in rows:
        image=row['image_id']; identity=identities[image]
        score=machine[(identity['channel'],images[image]['prompt_id'],int(identity['seed']),row['criterion_id'])]
        out=result[image]; answer=row['answer']; probability=score['normalized_yes']
        out['low_binary_mass']+=score['yes_no_mass']<.9
        out['non_binary_generated_answer']+=score['answer'].strip().lower().rstrip('.!') not in ('yes','no')
        out['machine_undefined']+=probability is None
        out['human_uncertain']+=answer=='uncertain'
        out['human_unanswered']+=answer==''
        if answer in ('yes','no') and probability is not None:
            out['certain_compared']+=1
            out['mismatches']+=(probability>=.5)!=(answer=='yes')
    for out in result.values():
        n=out['certain_compared']
        out['certain_answer_mismatch_fraction']=out['mismatches']/n if n else None
    prompts={}
    for prompt in sorted({r['prompt_id'] for r in image_rows}):
        prompts[prompt]={}
        for channel in ('flux2','ming'):
            selected=[result[image] for image in images if images[image]['prompt_id']==prompt and identities[image]['channel']==channel]
            values=[r['certain_answer_mismatch_fraction'] for r in selected if r['certain_answer_mismatch_fraction'] is not None]
            prompts[prompt][channel]=dict(images=len(selected),images_with_certain_comparisons=len(values),
                certain_compared=sum(r['certain_compared'] for r in selected),mismatches=sum(r['mismatches'] for r in selected),
                image_equal_weight_certain_mismatch_fraction=sum(values)/len(values) if values else None)
    return dict(images=result,prompts=prompts,prediction_threshold=.5,low_mass_excluded=False,
                uncertain_or_missing_imputed=False,independent_human_truth_certified=False)


def summarize(rows, image_rows, rubric, mapping, panel):
    checked = validate(rows, image_rows, rubric)
    identities = {r['image_id']: r for r in image_rows}
    if len(mapping) != 48 or {r['image_id'] for r in mapping} != set(identities):
        raise ValueError('private mapping grid mismatch')
    categories = {p['prompt_id']: p['category'] for p in panel['prompts']}
    if len(categories) != 12 or set(categories) != {r['prompt_id'] for r in image_rows}:
        raise ValueError('fixed prompt panel mismatch')
    grid = [(m['channel'], identities[m['image_id']]['prompt_id'], int(m['seed'])) for m in mapping]
    expected = {(c,p,s) for c in ('flux2','ming') for p in categories for s in (6910,6911)}
    if len(grid) != len(set(grid)) or set(grid) != expected:
        raise ValueError('paired generator/prompt/seed grid mismatch')
    images = {r['image_id']: r for r in checked['images']}
    joined = []
    for item in mapping:
        prompt = identities[item['image_id']]['prompt_id']
        joined.append(images[item['image_id']] | dict(channel=item['channel'], prompt_id=prompt,
                                                      category=categories[prompt],seed=int(item['seed'])))

    def group(items):
        complete = all(r['complete'] for r in items)
        return dict(images=len(items), completed_images=sum(r['complete'] for r in items),
                    yes=sum(r['yes'] for r in items), no=sum(r['no'] for r in items),
                    uncertain=sum(r['uncertain'] for r in items), unanswered=sum(r['unanswered'] for r in items),
                    complete=complete,
                    image_equal_weight_lower=sum(r['descriptive_satisfaction_lower'] for r in items)/len(items) if complete else None,
                    image_equal_weight_upper=sum(r['descriptive_satisfaction_upper'] for r in items)/len(items) if complete else None)

    models = {c: group([r for r in joined if r['channel']==c]) for c in ('flux2','ming')}
    by_category = {category: {c:group([r for r in joined if r['category']==category and r['channel']==c])
                              for c in models} for category in sorted(set(categories.values()))}
    prompts = {p:{c:group([r for r in joined if r['prompt_id']==p and r['channel']==c]) for c in models}
               for p in sorted(categories)}
    differences = {}
    for p, values in prompts.items():
        a,b = values['flux2'],values['ming']
        valid = a['complete'] and b['complete']
        differences[p] = dict(complete=valid,
            flux_minus_ming_lower=a['image_equal_weight_lower']-b['image_equal_weight_upper'] if valid else None,
            flux_minus_ming_upper=a['image_equal_weight_upper']-b['image_equal_weight_lower'] if valid else None)
    return dict(status='single_reviewer_descriptive_not_population_or_model_ranking',
                reviewer_id=checked['reviewer_id'], complete_export=checked['complete_export'],
                models=models, categories=by_category, prompts=prompts, paired_prompt_bounds=differences,
                images=joined, bounds_are_confidence_intervals=False, machine_scores_read=False,
                incomplete_groups_not_scored=True, cluster_unit='prompt_id',clusters=12)


def main():
    parser=argparse.ArgumentParser()
    for name in ('annotations','review','mapping','output'): parser.add_argument('--'+name,type=Path,required=True)
    parser.add_argument('--judge-run',type=Path,action='append',default=[])
    args=parser.parse_args()
    if args.output.exists(): raise FileExistsError('private output overwrite refused')
    rubric_path=Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json')
    panel_path=Path('research/artifacts/fresh_t2i_prompt_panel_2026-10-04.json')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(rubric_path)!=RUBRIC_SHA: raise ValueError('rubric changed')
    def read(path):
        with path.open(encoding='utf-8-sig',newline='') as handle:return list(csv.DictReader(handle))
    rows=read(args.annotations); images=read(args.review/'images.csv'); mapping=read(args.mapping)
    rubric=json.loads(rubric_path.read_text(encoding='utf-8'))
    result=summarize(rows,images,rubric,mapping,json.loads(panel_path.read_text(encoding='utf-8')))
    judges={}
    revisions={'Qwen/Qwen3.8-27B':'1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0',
               'google/gemma-4-26B-A4B-it':'4d7ae4984b7db7de8f8457170b3f1a419ee76d52'}
    for run in args.judge_run:
        receipt_path=run/'receipt.json';score_path=run/'scores.jsonl'
        receipt=json.loads(receipt_path.read_text(encoding='utf-8'));model=receipt['model']
        if (model not in revisions or receipt['revision']!=revisions[model] or model in judges
                or receipt['rubric_sha256']!=RUBRIC_SHA or receipt['human_labels_read'] is not False
                or receipt['expected_observations']!=336):raise ValueError('fixed judge receipt mismatch')
        scores=[json.loads(line) for line in score_path.read_text(encoding='utf-8').splitlines()]
        judges[model]=compare_judge(rows,images,mapping,rubric,scores)
        judges[model]['source_sha256']=dict(receipt=sha(receipt_path),scores=sha(score_path))
    result['judges']=judges
    result['machine_scores_read']=bool(judges)
    result['input_sha256']={name:sha(path) for name,path in dict(annotations=args.annotations,
        image_csv=args.review/'images.csv',mapping=args.mapping,rubric=rubric_path,panel=panel_path).items()}
    with args.output.open('x',encoding='utf-8') as handle:json.dump(result,handle,indent=2)
    print(json.dumps(dict(complete_export=result['complete_export'],clusters=12,private_output=True)))


if __name__=='__main__':main()
