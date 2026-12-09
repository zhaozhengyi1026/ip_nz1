"""Strict single-reviewer original-GenEval alignment; no conversion of historical quality labels."""
import argparse
from collections import defaultdict
from datetime import datetime
import hashlib,json,math,random,re
from pathlib import Path

SOURCES=('sdv2_historical','if_xl_historical','sdxl','qwen_image')
CATEGORIES=('single_object','two_object','counting','colors','position','color_attr')
CONTRASTS={'qwen_minus_sdv2':('qwen_image','sdv2_historical'),'qwen_minus_if_xl':('qwen_image','if_xl_historical')}
KINDS={'original_geneval_drift_bridge','original_geneval_drift_pilot_extension'}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text(encoding='utf-8-sig'))

def validate_export(doc,identity,identity_sha):
    if (doc.get('schema_version')!=1 or doc.get('study_kind')!=identity['study_kind'] or doc.get('study_kind') not in KINDS
        or doc.get('data_origin')!='human_review' or doc.get('blind') is not True
        or doc.get('review_set_sha256')!=identity_sha or doc.get('protocol_sha256')!=identity['protocol_sha256']
        or doc.get('review_protocol')!='original_geneval_bridge_whole_only_v1'):
        raise ValueError('human origin, study identity or reference protocol mismatch')
    person=doc.get('reviewer_id')
    if not isinstance(person,str) or not person.strip() or len(person)>80:raise ValueError('anonymous reviewer ID required')
    expected={r['item_id']:r for r in identity['items']};answers={}
    if len(expected)!=len(identity['items']):raise ValueError('duplicate blinded identity')
    for r in doc['reviews']:
        key=r.get('item_id')
        if key not in expected or key in answers or r.get('judgment_complete') is not True or r.get('image_sha256')!=expected[key]['image_sha256']:
            raise ValueError('unknown/duplicate image, incomplete judgment or image hash mismatch')
        if r.get('holistic_answer') not in ('yes','no','uncertain') or not isinstance(r.get('visual_notes'),str) or len(r['visual_notes'])>10000:
            raise ValueError('invalid judgment or note')
        stamp=datetime.fromisoformat(r['answered_at'].replace('Z','+00:00'))
        if stamp.tzinfo is None:raise ValueError('timezone-aware answer timestamp required')
        answers[key]=r
    if set(answers)!=set(expected):raise ValueError('complete review export required; missing answers cannot be filled')
    return person,answers

def describe(rows):
    eligible=[r for r in rows if r['H'] is not None]
    counts={k:0 for k in ['tp','tn','fp','fn']}
    for r in eligible:
        counts[('tp' if r['A'] else 'fn') if r['H'] else ('fp' if r['A'] else 'tn')]+=1
    n=len(eligible);auto=sum(r['A'] for r in eligible);human=sum(r['H'] for r in eligible)
    return {'images':len(rows),'definite_reference':n,'unresolved':len(rows)-n,**counts,
      'auto_accepts':auto,'human_accepts':human,'auto_accept_rate':auto/n if n else None,'human_accept_rate':human/n if n else None,
      'auto_accept_rate_all_images':sum(r['A'] for r in rows)/len(rows) if rows else None,
      'agreement':(counts['tp']+counts['tn'])/n if n else None,
      'signed_bias_micro':(counts['fp']-counts['fn'])/n if n else None}

def source_summary(rows):
    result={**describe(rows),'by_category':{c:describe([r for r in rows if r['category']==c]) for c in CATEGORIES}}
    missing=[c for c in CATEGORIES if result['by_category'][c]['definite_reference']==0]
    result['missing_categories_for_equal_weight']=missing
    result['signed_bias_six_category_equal_weight']=None if missing else sum(result['by_category'][c]['signed_bias_micro'] for c in CATEGORIES)/6
    return result

def percentile(xs,p):
    xs=sorted(xs);q=(len(xs)-1)*p;i=math.floor(q);j=math.ceil(q)
    return xs[i]+(xs[j]-xs[i])*(q-i)

def bootstrap(rows,resamples=2000,seed=6910,min_valid=200):
    if resamples<1 or not 1<=min_valid<=resamples:raise ValueError('invalid resampling budget')
    groups={c:defaultdict(list) for c in CATEGORIES}
    for r in rows:groups[r['category']][r['prompt_id']].append(r)
    sizes={c:len(g) for c,g in groups.items()}
    base={'unit':'prompt_cluster_all_four_sources_together_within_category','seed':seed,'resamples_requested':resamples,
          'prompt_clusters_by_category':sizes,'exploratory':True,'multiplicity_adjusted':False}
    # One bridge prompt per stratum gives a degenerate resampling distribution, not a useful CI.
    if any(n<2 for n in sizes.values()):
        return {**base,'status':'not_estimated_fewer_than_two_prompt_clusters_in_a_category','replicates_attempted':0,
                'intervals_95_percentile':{k:None for k in CONTRASTS}}
    rng=random.Random(seed);values={k:[] for k in CONTRASTS}
    for _ in range(resamples):
        sample=[r for c in CATEGORIES for key in rng.choices(sorted(groups[c]),k=sizes[c]) for r in groups[c][key]]
        biases={s:source_summary([r for r in sample if r['source']==s])['signed_bias_six_category_equal_weight'] for s in SOURCES}
        for name,(a,b) in CONTRASTS.items():
            if biases[a] is not None and biases[b] is not None:values[name].append(biases[a]-biases[b])
    return {**base,'status':'estimated_if_sufficient_valid_replicates','replicates_attempted':resamples,
            'valid_replicates':{k:len(v) for k,v in values.items()},
            'intervals_95_percentile':{k:[percentile(v,.025),percentile(v,.975)] if len(v)>=min_valid else None for k,v in values.items()}}

def analyze(rows,resamples=2000,seed=6910,min_valid=200):
    by_source={s:source_summary([r for r in rows if r['source']==s]) for s in SOURCES}
    biases={s:r['signed_bias_six_category_equal_weight'] for s,r in by_source.items()}
    return {'kind':'original_geneval_single_reviewer_measurement_stability_exploratory','reviewer_count':1,
      'reference':'single_reviewer_definite_whole_only_not_multi_person_consensus','overall_descriptive':describe(rows),
      'by_source':by_source,'by_category':{c:describe([r for r in rows if r['category']==c]) for c in CATEGORIES},
      'contrasts_six_category_equal_weight':{k:None if biases[a] is None or biases[b] is None else biases[a]-biases[b] for k,(a,b) in CONTRASTS.items()},
      'bootstrap':bootstrap(rows,resamples,seed,min_valid),'historical_quality_converted':False,
      'uncertain_filled_as_no':False,'cross_person_agreement_claim':False,'causal_time_drift_claim':False}

def load_machine(runs,stages):
    machine={};signatures=set();evidence=[]
    if len(runs)!=len(stages):raise ValueError('each scoring run requires its frozen source stage')
    for run,stage in zip(runs,stages):
        for name,expected in read(stage/'source-hashes.json').items():
            if sha(stage/name)!=expected:raise ValueError('frozen scoring source changed')
        report=read(run/'validation/result.json');manifest=read(run/'full-manifest.json')
        if not report['completed'] or report.get('human_labels')!=0 or report['manifest_sha256']!=sha(run/'full-manifest.json'):
            raise ValueError('machine run incomplete or manifest mismatch')
        if report['worker_sha256']!=sha(stage/'scripts/validate_original_geneval_pretrained.py') or report['upstream_sha256']!=sha(stage/'upstream/evaluate_images.py'):
            raise ValueError('machine source identity mismatch')
        paths=[run/'validation'/(n+'.json') for n in ['legacy_primary','legacy_repeat','modern_sensitivity']]
        if len({sha(p) for p in paths})!=1:raise ValueError('three machine replay passes are not identical')
        rows=read(paths[0]);expected={r['sample_id']:r for r in manifest}
        if len(rows)!=len(expected) or len(expected)!=report['images']:raise ValueError('incomplete machine image grid')
        signature={k:report[k] for k in ['weights','upstream_sha256','config_sha256','thresholds','primary_color_helper','deterministic_controls','CUBLAS_WORKSPACE_CONFIG','torch','mmcv','mmdet']}
        signature['clip_transform']=re.sub(r' at 0x[0-9a-fA-F]+',' at <address>',report['clip_transform'])
        signatures.add(json.dumps(signature,sort_keys=True))
        for r in rows:
            sid=r['sample_id'];m=expected.get(sid)
            if sid in machine or m is None or any(r[k]!=m[k] for k in ['source','prompt_id','image_sha256']) or type(r['result']['correct']) is not bool:
                raise ValueError('duplicate/unknown machine image or nonbinary prediction')
            if json.loads(r['result']['metadata'])!=m['metadata'] or sha(m['image_path'])!=m['image_sha256']:
                raise ValueError('machine image or prompt metadata changed')
            machine[sid]={**r,'metadata':m['metadata']}
        evidence.append({'run':str(run),'primary_sha256':sha(paths[0]),'manifest_sha256':sha(run/'full-manifest.json'),'result_sha256':sha(run/'validation/result.json')})
    if len(signatures)!=1:raise ValueError('machine runs use different methods or runtime controls')
    return machine,evidence

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['reviews','identity-map','scoring','scoring-stage']:p.add_argument('--'+k,type=Path,nargs='+',required=True)
    p.add_argument('--output',type=Path,required=True);p.add_argument('--allow-single-reviewer',action='store_true')
    p.add_argument('--resamples',type=int,default=2000);p.add_argument('--seed',type=int,default=6910);p.add_argument('--min-valid',type=int,default=200)
    a=p.parse_args()
    if not a.allow_single_reviewer:raise ValueError('single-reviewer exploratory mode must be explicit')
    if not a.output.resolve().is_relative_to(Path('Temp').resolve()) or a.output.exists():raise ValueError('fresh project Temp output required')
    if len(a.reviews)!=len(a.identity_map):raise ValueError('each review needs its own immutable identity map')
    machine,evidence=load_machine(a.scoring,a.scoring_stage)
    rows=[];seen=set();people=set();protocols=set();inputs=[]
    for review_path,identity_path in zip(a.reviews,a.identity_map):
        identity=read(identity_path);doc=read(review_path)
        if identity.get('schema_version')!=1:raise ValueError('unsupported identity schema')
        person,answers=validate_export(doc,identity,sha(identity_path));people.add(person);protocols.add(identity['protocol_sha256'])
        inputs.append({'review_sha256':sha(review_path),'identity_sha256':sha(identity_path),'protocol_sha256':identity['protocol_sha256']})
        for item in identity['items']:
            sid=item['sample_id'];m=machine.get(sid);r=answers[item['item_id']]
            if sid in seen or m is None or any(item[k]!=m[k] for k in ['source','prompt_id','image_sha256','metadata']):raise ValueError('review/machine identity mismatch or duplicate sample')
            if item['category']!=m['metadata']['tag'] or item['category'] not in CATEGORIES or item['source'] not in SOURCES:raise ValueError('unknown category/source')
            seen.add(sid)
            rows.append({'sample_id':sid,'prompt_id':item['prompt_id'],'source':item['source'],'category':item['category'],
              'A':int(m['result']['correct']),'H':{'yes':1,'no':0,'uncertain':None}[r['holistic_answer']],
              'human_answer':r['holistic_answer'],'visual_notes':r['visual_notes'],'machine_reason':m['result']['reason']})
    if len(people)!=1 or len(protocols)!=1 or seen!=set(machine):raise ValueError('one declared reviewer, one unchanged protocol and complete image coverage required')
    grid=defaultdict(list)
    for r in rows:grid[r['prompt_id']].append(r)
    if any(len(v)!=4 or {r['source'] for r in v}!=set(SOURCES) or len({r['category'] for r in v})!=1 for v in grid.values()):raise ValueError('complete four-source prompt grid required')
    report=analyze(rows,a.resamples,a.seed,a.min_valid)
    report.update(input_images=len(rows),input_prompt_clusters=len(grid),reference_protocol_sha256=next(iter(protocols)),
                  input_hashes=inputs,machine_evidence=evidence,analysis_source_sha256=sha(__file__),
                  note_images=sum(bool(r['visual_notes'].strip()) for r in rows))
    a.output.mkdir(parents=True,exist_ok=False)
    for name,value in [('analysis.json',report),('private-aligned-rows.json',rows),('private-disagreements.json',[r for r in rows if r['H'] is not None and r['A']!=r['H']])]:
        with (a.output/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(json.dumps({'overall':report['overall_descriptive'],'source_biases':{s:r['signed_bias_six_category_equal_weight'] for s,r in report['by_source'].items()},'contrasts':report['contrasts_six_category_equal_weight'],'bootstrap':report['bootstrap']}))

if __name__=='__main__':main()
