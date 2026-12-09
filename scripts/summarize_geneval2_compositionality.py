"""Descriptive post-hoc complexity and skill summaries from verified existing reviews.

No new labels, score thresholds, model calls or independent-atom inference.
"""
import argparse
from collections import defaultdict
import json
from pathlib import Path
try:
    from .analyze_geneval2_human_alignment import load_scores,load_reviews,consensus,auc,METHODS
    from .run_geneval2_scores import file_hash,digest
except ImportError:
    from analyze_geneval2_human_alignment import load_scores,load_reviews,consensus,auc,METHODS
    from run_geneval2_scores import file_hash,digest


def summarize(rows):
    definite=[r for r in rows if r['label'] is not None]
    atoms=[(h,a,p) for r in rows for h,a,p in zip(r['human_atoms'],r['hard_atoms'],r['soft_atoms']) if h is not None]
    n=len(definite);yes=sum(r['label'] for r in definite)
    human_yes=sum(h for h,_,_ in atoms);human_no=len(atoms)-human_yes
    fp=sum(h==0 and a for h,a,_ in atoms);fn=sum(h==1 and not a for h,a,_ in atoms)
    return {'images':len(rows),'prompt_clusters':len({r['prompt_id'] for r in rows}),
      'reference_definite_images':n,'unresolved_images':len(rows)-n,'human_prompt_yes':yes,
      'human_prompt_rate':yes/n if n else None,'condition_answers':sum(len(r['human_atoms']) for r in rows),
      'definite_conditions':len(atoms),'human_condition_yes':human_yes,'human_condition_no':human_no,
      'human_condition_rate':human_yes/len(atoms) if atoms else None,
      'hard_condition_fp':fp,'hard_condition_fn':fn,
      'hard_condition_fpr':fp/human_no if human_no else None,'hard_condition_fnr':fn/human_yes if human_yes else None,
      'mean_soft_condition_score':sum(p for _,_,p in atoms)/len(atoms) if atoms else None,
      'bulk_event_images':sum(r['bulk_event'] for r in rows),
      'auroc_descriptive':{m:auc([r['label'] for r in definite],[r['scores'][m] for r in definite]) for m in METHODS}}


def analyze(rows):
    models=sorted({r['generator'] for r in rows});levels=sorted({r['atomicity'] for r in rows})
    result={'overall':summarize(rows),
      'by_generator':{g:summarize([r for r in rows if r['generator']==g]) for g in models},
      'by_atomicity':{str(n):summarize([r for r in rows if r['atomicity']==n]) for n in levels},
      'by_generator_atomicity':{g:{str(n):summarize([r for r in rows if r['generator']==g and r['atomicity']==n]) for n in levels} for g in models}}
    # Conditions are a distinct descriptive unit, never extra image observations.
    skills=defaultdict(list)
    for r in rows:
        for name,h,a in zip(r['skills'],r['human_atoms'],r['hard_atoms']):
            if h is not None:skills[name].append((h,a))
    result['by_skill']={name:{'conditions':len(v),'human_yes':sum(h for h,_ in v),
      'human_no':sum(1-h for h,_ in v),'fp':sum(h==0 and a for h,a in v),'fn':sum(h==1 and not a for h,a in v)} for name,v in sorted(skills.items())}
    return result


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scoring',type=Path,nargs='+',required=True)
    for key in ['review','identity','panel','existing-analysis','output']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists() or not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('fresh project Temp output required')
    machine=load_scores(a.scoring);items,people,origin=load_reviews([a.review],a.identity,a.panel,machine)
    if origin!='human_review' or len(people)!=1:raise ValueError('one real reviewer required')
    reviews=next(iter(people.values()))
    if set(reviews)!=set(items):raise ValueError('complete actual review coverage required')
    panel={r['prompt_id']:r for r in json.loads(a.panel.read_text(encoding='utf-8'))};rows=[]
    for ident,r in reviews.items():
        s=machine[items[ident]['sample_id']];truth=consensus([r['atom_answers']],len(s['soft_atoms']))
        if len(s['skills'])!=len(truth['atoms']):raise ValueError('condition/skill mismatch')
        rows.append({'prompt_id':s['prompt_id'],'generator':s['generator'],'atomicity':panel[s['prompt_id']]['atom_count'],
          'label':truth['primary'],'human_atoms':truth['atoms'],'hard_atoms':s['hard_atoms'],'soft_atoms':s['soft_atoms'],
          'skills':s['skills'],'scores':s['scores'],'bulk_event':bool(r.get('atom_bulk_yes_at'))})
    groups=defaultdict(list)
    for r in rows:groups[r['prompt_id']].append(r)
    if any(len(v)!=2 or len({r['generator'] for r in v})!=2 for v in groups.values()):raise ValueError('paired two-generator prompt coverage required')
    result=analyze(rows);existing=json.loads(a.existing_analysis.read_text(encoding='utf-8'))
    for group,expected in [(result['overall'],existing['primary_pooled'])]+[(result['by_generator'][g],v) for g,v in existing['primary_by_generator'].items()]:
        if group['auroc_descriptive']!=expected['auroc'] or group['human_prompt_yes']!=expected['positives'] or group['reference_definite_images']!=expected['images']:
            raise ValueError('new descriptive join disagrees with existing frozen primary analysis')
    result.update(scope='posthoc_descriptive_existing_single_reviewer_pilot_not_new_primary_or_causal_test',
      no_new_labels_or_model_calls=True,atom_answers_not_independent=True,whole_and_atoms_not_independent=True,
      atomicity_not_question_count=True,no_confidence_intervals_or_hypothesis_tests_added=True,
      input_sha256={k:file_hash(getattr(a,k)) for k in ['review','identity','panel','existing_analysis']},
      analysis_source_sha256=file_hash(Path(__file__)),machine_evidence_sha256=digest(sorted(s['evidence_sha256'] for s in machine.values())))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    with a.output.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2,allow_nan=False)
    print(json.dumps({'overall':result['overall'],'atomicity_human_prompt_yes':{n:(r['human_prompt_yes'],r['reference_definite_images']) for n,r in result['by_atomicity'].items()},'by_skill':result['by_skill']}))

if __name__=='__main__':main()
