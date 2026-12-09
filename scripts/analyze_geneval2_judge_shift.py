"""Same-image, same-reference exploratory comparison of two fixed judge versions."""
import argparse,json,random
from collections import defaultdict
from pathlib import Path
try:
    from . import analyze_geneval2_human_alignment as base
    from . import run_geneval2_scores as common
    from .verify_geneval2_earlier_judge import verify as verify_earlier
except ImportError:
    import analyze_geneval2_human_alignment as base
    import run_geneval2_scores as common
    from verify_geneval2_earlier_judge import verify as verify_earlier

JUDGES=('earlier_qwen25_7b','recent_qwen3_8b')
SOURCES=('sdxl','qwen_image')
CONTRASTS=base.CONTRASTS

def scope_summary(rows,judge,score_key='scores'):
    definite=[r for r in rows if r['label'] is not None];labels=[r['label'] for r in definite]
    auc={m:base.auc(labels,[r[score_key][judge][m] for r in definite]) for m in base.METHODS}
    return {'images':len(rows),'definite_images':len(definite),'unresolved_images':len(rows)-len(definite),
      'positives':sum(labels),'negatives':len(labels)-sum(labels),'auroc':auc,
      'differences':{a+'_minus_'+b:auc[a]-auc[b] if auc[a] is not None else None for a,b in CONTRASTS}}

def points(rows,score_key='scores'):
    scopes={'pooled':rows,**{s:[r for r in rows if r['source']==s] for s in SOURCES}}
    out={j:{s:scope_summary(rs,j,score_key) for s,rs in scopes.items()} for j in JUDGES}
    for j in JUDGES:
        a=out[j]['qwen_image']['differences']['soft_tifa_gm_minus_vqascore'];b=out[j]['sdxl']['differences']['soft_tifa_gm_minus_vqascore']
        out[j]['I']=None if a is None or b is None else a-b
    early=out[JUDGES[0]]['I'];recent=out[JUDGES[1]]['I']
    out['earlier_minus_recent_I']=None if early is None or recent is None else early-recent
    return out

def flatten(result):
    out={}
    for j in JUDGES:
        for s in ['pooled',*SOURCES]:
            for name,v in result[j][s]['differences'].items():out[j+'/'+s+'/'+name]=v
        out[j+'/I']=result[j]['I']
    out['earlier_minus_recent_I']=result['earlier_minus_recent_I']
    return out

def bootstrap(rows,resamples=2000,seed=6910,min_valid=200):
    if resamples<1 or not 1<=min_valid<=resamples:raise ValueError('invalid resampling budget')
    groups=defaultdict(list)
    for r in rows:groups[r['prompt_id']].append(r)
    keys=sorted(groups);rng=random.Random(seed);values={k:[] for k in flatten(points(rows))}
    for _ in range(resamples if keys else 0):
        sample=[r for key in rng.choices(keys,k=len(keys)) for r in groups[key]]
        for name,value in flatten(points(sample)).items():
            if value is not None:values[name].append(value)
    return {'unit':'prompt_cluster_all_generators_all_judges_all_methods_together','prompt_clusters':len(keys),
      'resamples_requested':resamples,'replicates_attempted':resamples if keys else 0,'seed':seed,
      'valid_replicates':{k:len(v) for k,v in values.items()},
      'invalid_replicates':{k:(resamples if keys else 0)-len(v) for k,v in values.items()},
      'intervals_95_percentile':{k:[base.percentile(v,.025),base.percentile(v,.975)] if len(v)>=min_valid else None for k,v in values.items()},
      'min_valid':min_valid,'exploratory':True,'multiplicity_adjusted':False}

def load_earlier(run,stage):
    proof=verify_earlier(run,stage)
    if proof['phase']!='full' or proof['images']!=128 or proof['queries']!=1068:raise ValueError('complete fixed full128 earlier-judge run required')
    doc=json.loads((run/'run.json').read_text());cfg=doc['config'];machine={}
    identity=json.loads((stage/'model-identity.json').read_text())
    weights=json.loads((run/'weights-verification.json').read_text())
    tokenizer=json.loads((stage/'tokenizer-probe.json').read_text())
    runtime=json.loads((run/'runtime.json').read_text())
    assert weights['weights']==identity['weights'] and weights['identity_sha256']==cfg['model_identity_sha256']
    assert (weights['model'],weights['revision'])==(cfg['model'],cfg['revision'])
    assert cfg['tokenizer_gate_sha256']==common.file_hash(stage/'tokenizer-probe.json')
    assert (runtime['model'],runtime['revision'])==(cfg['model'],cfg['revision'])
    assert runtime['image_processor']==tokenizer['image_processor'] and runtime['chat_template_sha256']==tokenizer['chat_template_sha256']
    assert runtime['native_generation_config']['repetition_penalty']==1.05
    assert runtime['generation_overrides']=={'max_new_tokens':1,'do_sample':False,'output_scores':True,'return_dict_in_generate':True}
    assert all(runtime[k]==tokenizer[k] for k in ['torch','transformers','python','gpu'])
    for t in cfg['tasks']:
        item={k:t[k] for k in ['sample_id','prompt_id','generator','image_sha256']}
        records=[common.read_checkpoint(run/(t['sample_id']+'--'+q['query_id']+'.json'),doc['fingerprint'],q,item) for q in t['queries']]
        if any(r is None for r in records):raise ValueError('missing earlier query')
        atoms=[r['scores'] for r in records[1:]];soft=[r['official_soft'] for r in atoms];single=[r['single_token_soft'] for r in atoms]
        ag=common.aggregate(soft);sg=common.aggregate(single);hard=[r['official_hard'] for r in atoms]
        machine[t['sample_id']]={**item,'queries':t['queries'][1:],'skills':t['skills'],'hard_atoms':hard,'soft_atoms':soft,
          'scores':{'vqascore':records[0]['scores']['official_soft'],'tifa':sum(hard)/len(hard),'soft_tifa_am':ag['am'],'soft_tifa_gm':ag['gm']},
          'single_token_scores':{'vqascore':records[0]['scores']['single_token_soft'],'tifa':sum(hard)/len(hard),'soft_tifa_am':sg['am'],'soft_tifa_gm':sg['gm']}}
    return machine,proof

def confusion(rows,judge):
    out={}
    for source in ['pooled',*SOURCES]:
        pairs=[(h,a) for r in rows if source=='pooled' or r['source']==source for h,a in zip(r['human_atoms'],r['hard_atoms'][judge]) if h is not None]
        out[source]={'conditions':len(pairs),'tp':sum(h==1 and a==1 for h,a in pairs),'tn':sum(h==0 and a==0 for h,a in pairs),
                     'fp':sum(h==0 and a==1 for h,a in pairs),'fn':sum(h==1 and a==0 for h,a in pairs)}
    return out

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--baseline-scoring',type=Path,nargs='+',required=True)
    for k in ['earlier-scoring','earlier-stage','review','identity','panel','baseline-analysis','output']:p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--allow-single-reviewer',action='store_true');p.add_argument('--resamples',type=int,default=2000)
    p.add_argument('--seed',type=int,default=6910);p.add_argument('--min-valid',type=int,default=200)
    a=p.parse_args()
    if not a.allow_single_reviewer:raise ValueError('single reviewer mode must be explicit')
    if a.output.exists() or not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('fresh private project Temp output required')
    recent=base.load_scores(a.baseline_scoring);early,proof=load_earlier(a.earlier_scoring,a.earlier_stage)
    items,people,origin=base.load_reviews([a.review],a.identity,a.panel,recent)
    if origin!='human_review' or len(people)!=1:raise ValueError('one actual reviewer, no synthetic substitution')
    answers=next(iter(people.values()))
    if set(answers)!=set(items) or set(early)!=set(recent):raise ValueError('complete matched images required')
    baseline=json.loads(a.baseline_analysis.read_text());sha=common.file_hash
    assert baseline['panel_sha256']==sha(a.panel) and baseline['identity_map_sha256']==sha(a.identity)
    assert baseline['reviewer_export_sha256']==[sha(a.review)]
    assert baseline['machine_evidence_sha256']==common.digest({k:v['evidence_sha256'] for k,v in recent.items()})
    rows=[]
    for ident,r in answers.items():
        sid=items[ident]['sample_id'];old=recent[sid];new=early[sid]
        if any(old[k]!=new[k] for k in ['prompt_id','generator','image_sha256','skills','queries']):raise ValueError('judge runs differ in source/image/question/aliases')
        truth=base.consensus([r['atom_answers']],len(old['soft_atoms']))
        source='qwen_image' if old['generator'].startswith('Qwen/Qwen-Image@') else 'sdxl' if old['generator'].startswith('stabilityai/stable-diffusion-xl-base-1.0@') else None
        if source is None:raise ValueError('unexpected source')
        rows.append({'sample_id':sid,'prompt_id':old['prompt_id'],'source':source,'label':truth['primary'],'human_atoms':truth['atoms'],
          'bulk_event':bool(r.get('atom_bulk_yes_at')),'scores':{JUDGES[0]:new['scores'],JUDGES[1]:old['scores']},
          'single_token_scores':{JUDGES[0]:new['single_token_scores'],JUDGES[1]:old['single_token_scores']},
          'hard_atoms':{JUDGES[0]:new['hard_atoms'],JUDGES[1]:old['hard_atoms']}})
    groups=defaultdict(list)
    for r in rows:groups[r['prompt_id']].append(r)
    assert len(rows)==128 and len(groups)==64 and all(len(v)==2 and {r['source'] for r in v}==set(SOURCES) for v in groups.values())
    result=points(rows)
    refs={'pooled':baseline['primary_pooled'],**{('qwen_image' if g.startswith('Qwen/') else 'sdxl'):v for g,v in baseline['primary_by_generator'].items()}}
    for scope,ref in refs.items():
        got=result[JUDGES[1]][scope];assert got['auroc']==ref['auroc'] and got['positives']==ref['positives'] and got['definite_images']==ref['images']
    ci=bootstrap(rows,a.resamples,a.seed,a.min_valid)
    if (a.resamples,a.seed,a.min_valid)==(2000,6910,200):
        for scope,ref in refs.items():
            for name,interval in ref['bootstrap']['intervals_95_percentile'].items():
                key=JUDGES[1]+'/'+scope+'/'+name
                assert ci['intervals_95_percentile'][key]==interval and ci['valid_replicates'][key]==ref['bootstrap']['valid_replicates']
    remaining=[r for r in rows if not r['bulk_event']]
    report={'scope':'same128_two_fixed_judges_single_reviewer_posthoc_exploratory_not_time_causal','points':result,'bootstrap':ci,
      'hard_condition_confusion':{j:confusion(rows,j) for j in JUDGES},
      'single_token_sensitivity_same_reference_descriptive':points(rows,'single_token_scores'),
      'workflow_exclusion_posthoc_not_causal':{'excluded_images':len(rows)-len(remaining),'points':points(remaining),'bootstrap':bootstrap(remaining,a.resamples,a.seed,a.min_valid)},
      'earlier_technical_proof':proof,'baseline_points_and_intervals_unchanged':True,'reference_unchanged':True,
      'no_new_human_labels':True,'pooled_auc_not_substitute_for_source_auc':True,'soft_scores_not_calibrated_probabilities':True,
      'input_sha256':{k:sha(getattr(a,k)) for k in ['review','identity','panel','baseline_analysis']},
      'earlier_run_sha256':sha(a.earlier_scoring/'run.json'),'analysis_sha256':sha(Path(__file__))}
    report['analysis_dependencies_sha256']={name:sha(Path(__file__).with_name(name)) for name in
      ['analyze_geneval2_human_alignment.py','run_geneval2_scores.py','verify_geneval2_earlier_judge.py','verify_geneval2_run.py']}
    a.output.mkdir(parents=True,exist_ok=False)
    for name,data in [('analysis.json',report),('private-matched-rows.json',rows)]:
        with (a.output/name).open('x',encoding='utf-8') as f:json.dump(data,f,indent=2,allow_nan=False)
    print(json.dumps({'points':result,'interaction_intervals':{k:v for k,v in ci['intervals_95_percentile'].items() if k.endswith('/I') or k=='earlier_minus_recent_I'}}))

if __name__=='__main__':main()
