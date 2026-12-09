"""Describe official judge disagreements with a human reference; no model calls.

Uses strict original input validation. Detailed labels/identities stay under Temp.
Single-reviewer results are descriptive and do not establish ground truth.
"""
from __future__ import annotations
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path

try:
    from .analyze_geneval2_human_alignment import load_scores,load_reviews
except ImportError:
    from analyze_geneval2_human_alignment import load_scores,load_reviews


def confusion(rows):
    result = dict(tp=0,tn=0,fp=0,fn=0)
    for r in rows:
        if type(r['human']) is not int or type(r['hard']) is not int or r['human'] not in (0,1) or r['hard'] not in (0,1):
            raise ValueError('definite binary human and judge labels required')
        result[('tp' if r['hard'] else 'fn') if r['human'] else ('fp' if r['hard'] else 'tn')] += 1
    yes = result['tp']+result['fn']; no = result['tn']+result['fp']
    return {**result,'conditions':len(rows),'images':len({r['sample_id'] for r in rows}),
            'prompts':len({r['prompt_id'] for r in rows}),
            'human_yes':yes,'human_no':no,
            'false_accept_among_human_no':result['fp']/no if no else None,
            'false_reject_among_human_yes':result['fn']/yes if yes else None,
            'disagreement_images':len({r['sample_id'] for r in rows if r['hard']!=r['human']})}


def image_flags(atoms):
    if not atoms:raise ValueError('nonempty image conditions required')
    human_pass=all(a['human'] for a in atoms);hard_pass=all(a['hard'] for a in atoms)
    return {'human_all_pass':human_pass,'judge_hard_all_pass':hard_pass,
            'fp_conditions':sum(a['human']==0 and a['hard']==1 for a in atoms),
            'fn_conditions':sum(a['human']==1 and a['hard']==0 for a in atoms),
            'hard_all_pass_but_human_fail':hard_pass and not human_pass,
            'hard_reject_but_human_all_pass':human_pass and not hard_pass}


def diagnose(scoring,reviews,identity,panel,output):
    if output.exists():raise FileExistsError(output)
    if not output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('private outputs must be under project Temp')
    machine=load_scores(scoring)
    items,people,origin=load_reviews(reviews,identity,panel,machine)
    if len(people)!=1:raise ValueError('this diagnostic currently supports the declared single-reviewer design')
    answers=next(iter(people.values()))
    if set(answers)!=set(items):raise ValueError('full review required')
    prompts={p['prompt_id']:p for p in json.loads(panel.read_text(encoding='utf-8'))}
    atoms=[];images=[]
    for item_id,r in sorted(answers.items()):
        item=items[item_id];source=machine[item['sample_id']];prompt=prompts[source['prompt_id']]
        if any(a not in ('yes','no') for a in r['atom_answers']):raise ValueError('uncertain input needs a separate denominator policy')
        current=[]
        for i,(human,hard,soft,skill,query) in enumerate(zip(r['atom_answers'],source['hard_atoms'],source['soft_atoms'],source['skills'],source['queries'])):
            if len(source['skills'])!=len(r['atom_answers']):raise ValueError('skills not aligned with conditions')
            row={'sample_id':source['sample_id'],'prompt_id':source['prompt_id'],'generator':source['generator'],
                 'condition_index':i,'skill':skill,'human':int(human=='yes'),'hard':hard,'soft':soft,
                 'question':prompt['vqa_list'][i][0],'target':prompt['vqa_list'][i][1],
                 'bulk_event':bool(r.get('atom_bulk_yes_at'))}
            current.append(row);atoms.append(row)
        images.append({'sample_id':source['sample_id'],'prompt_id':source['prompt_id'],'generator':source['generator'],
                       'prompt':prompt['prompt'],'atom_count':prompt['atom_count'],'conditions':len(current),
                       'bulk_event':bool(r.get('atom_bulk_yes_at')),**image_flags(current),**source['scores'],
                       'am_minus_gm':source['scores']['soft_tifa_am']-source['scores']['soft_tifa_gm'],
                       'mismatches':[a for a in current if a['human']!=a['hard']]})
    generators=sorted({r['generator'] for r in atoms});skills=sorted({r['skill'] for r in atoms})
    def image_counts(rows):
        return {'images':len(rows),'human_all_pass':sum(r['human_all_pass'] for r in rows),
                'judge_hard_all_pass':sum(r['judge_hard_all_pass'] for r in rows),
                'hard_all_pass_but_human_fail':sum(r['hard_all_pass_but_human_fail'] for r in rows),
                'hard_reject_but_human_all_pass':sum(r['hard_reject_but_human_all_pass'] for r in rows),
                'images_with_atom_fp':sum(r['fp_conditions']>0 for r in rows),
                'images_with_atom_fn':sum(r['fn_conditions']>0 for r in rows),
                'bulk_event_images':sum(r['bulk_event'] for r in rows)}
    summary={'kind':'single_reviewer_reference_disagreement_not_ground_truth','overall':confusion(atoms),
             'by_skill':{s:confusion([r for r in atoms if r['skill']==s]) for s in skills},
             'by_generator':{g:{'conditions':confusion([r for r in atoms if r['generator']==g]),
                                'images':image_counts([r for r in images if r['generator']==g]),
                                'by_skill':{s:confusion([r for r in atoms if r['generator']==g and r['skill']==s]) for s in skills}} for g in generators},
             'image_counts':image_counts(images),
             'without_recorded_bulk_event':confusion([r for r in atoms if not r['bulk_event']]),
             'by_atomicity':{str(n):image_counts([r for r in images if r['atom_count']==n]) for n in sorted({r['atom_count'] for r in images})},
             'rules':{'hard_score':'official_hard','soft_threshold_used':False,'atomic_rows_independent_for_inference':False,
                      'human_reference':'single_reviewer; simultaneous conditions; bulk-yes action disclosed',
                      'no_ground_truth_or_causal_drift_claim':True}}
    examples={}
    for s in skills:
        candidates=[r for r in atoms if r['skill']==s and r['human']==0 and r['hard']==1]
        examples[s+'_fp_by_stable_identity']=sorted(candidates,key=lambda r:(r['sample_id'],r['condition_index']))[:2]
    examples['all_hard_pass_human_fail_by_highest_am']=sorted([r for r in images if r['hard_all_pass_but_human_fail']],key=lambda r:(-r['soft_tifa_am'],r['sample_id']))[:6]
    examples['human_fail_largest_am_gm_gap']=sorted([r for r in images if not r['human_all_pass']],key=lambda r:(-r['am_minus_gm'],r['sample_id']))[:6]
    summary['evidence']={'review_sha256':[hashlib.sha256(p.read_bytes()).hexdigest() for p in reviews],
                         'identity_sha256':hashlib.sha256(identity.read_bytes()).hexdigest(),
                         'panel_sha256':hashlib.sha256(panel.read_bytes()).hexdigest(),
                         'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    output.mkdir(parents=True)
    for name,value in [('summary.json',summary),('private-conditions.json',atoms),('private-images.json',images),('private-candidates.json',examples)]:
        with (output/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)
    return summary


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scoring',nargs='+',type=Path,required=True)
    p.add_argument('--reviews',nargs='+',type=Path,required=True)
    for key in ['identity-map','panel','output']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();s=diagnose(a.scoring,a.reviews,a.identity_map,a.panel,a.output)
    print(json.dumps({'kind':s['kind'],'overall':s['overall'],'by_skill':s['by_skill'],'image_counts':s['image_counts']}))


if __name__=='__main__':main()
