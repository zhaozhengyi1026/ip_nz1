"""Private descriptive human summaries; no VLM predictions or invented labels."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from check_fresh_t2i_annotations import validate, RUBRIC_SHA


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
    args=parser.parse_args()
    if args.output.exists(): raise FileExistsError('private output overwrite refused')
    rubric_path=Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json')
    panel_path=Path('research/artifacts/fresh_t2i_prompt_panel_2026-10-04.json')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(rubric_path)!=RUBRIC_SHA: raise ValueError('rubric changed')
    def read(path):
        with path.open(encoding='utf-8-sig',newline='') as handle:return list(csv.DictReader(handle))
    result=summarize(read(args.annotations),read(args.review/'images.csv'),json.loads(rubric_path.read_text(encoding='utf-8')),
                     read(args.mapping),json.loads(panel_path.read_text(encoding='utf-8')))
    result['input_sha256']={name:sha(path) for name,path in dict(annotations=args.annotations,
        image_csv=args.review/'images.csv',mapping=args.mapping,rubric=rubric_path,panel=panel_path).items()}
    with args.output.open('x',encoding='utf-8') as handle:json.dump(result,handle,indent=2)
    print(json.dumps(dict(complete_export=result['complete_export'],clusters=12,private_output=True)))


if __name__=='__main__':main()
