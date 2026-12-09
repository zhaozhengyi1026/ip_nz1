"""Single-reviewer challenge analysis, clustering A/B variants and models by pair.

Reuses validated ranking/consensus calculations without treating paired seeds as
independent prompts. Does not generate or repair human answers.
"""
import argparse
from collections import Counter
import copy
import hashlib
import json
from pathlib import Path

try:
    from .analyze_geneval2_human_alignment import load_scores,load_reviews,analyze
    from .prepare_geneval2_challenge import validate_panel
except ImportError:
    from analyze_geneval2_human_alignment import load_scores,load_reviews,analyze
    from prepare_geneval2_challenge import validate_panel

def cluster_by_pair(machine,panel):
    validate_panel(panel)
    lookup={r['prompt_id']:r for r in panel}
    result=copy.deepcopy(machine)
    for g in {r['generator'] for r in machine.values()}:
        ids=[r['prompt_id'] for r in machine.values() if r['generator']==g]
        if len(ids)!=len(set(ids)) or set(ids)!=set(lookup):raise ValueError('complete A/B grid required for each generator')
    for row in result.values():
        original=row['prompt_id'];row['original_prompt_id']=original
        row['prompt_id']=lookup[original]['pair_id']
    return result

def relabel_cluster_metadata(value):
    if isinstance(value,dict):
        if 'images' in value and 'prompts' in value and 'auroc' in value:
            value['pair_clusters']=value.pop('prompts')
        if value.get('unit')=='prompt_cluster_all_generators_together':value['unit']='pair_cluster_A_B_and_all_generators_together'
        for item in list(value.values()):relabel_cluster_metadata(item)
    elif isinstance(value,list):
        for item in value:relabel_cluster_metadata(item)
    return value

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--scoring',type=Path,nargs='+',required=True)
    p.add_argument('--reviews',type=Path,nargs='+',required=True)
    for key in ['identity-map','panel','output']:p.add_argument('--'+key,type=Path,required=True)
    p.add_argument('--allow-single-reviewer',action='store_true')
    p.add_argument('--allow-synthetic',action='store_true',help='test-only explicit mode; output marked synthetic')
    p.add_argument('--resamples',type=int,default=2000);p.add_argument('--seed',type=int,default=6910);p.add_argument('--min-valid',type=int,default=200)
    a=p.parse_args()
    if a.output.exists():raise FileExistsError(a.output)
    if not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('private analysis outputs must be under Temp')
    panel=json.loads(a.panel.read_text(encoding='utf-8'));validate_panel(panel)
    machine=load_scores(a.scoring)
    items,reviews,origin=load_reviews(a.reviews,a.identity_map,a.panel,machine,a.allow_synthetic)
    if len(reviews)!=1:raise ValueError('current challenge design is single reviewer')
    clustered=cluster_by_pair(machine,panel)
    report=relabel_cluster_metadata(analyze(clustered,items,reviews,a.resamples,a.seed,a.min_valid,allow_single=a.allow_single_reviewer))
    rows=list(next(iter(reviews.values())).values())
    report.update(kind='synthetic_challenge_test_only' if origin=='synthetic_test' else 'challenge_single_reviewer_pair_cluster_analysis',data_origin=origin,
                  input_prompt_variants=len(panel),input_pairs=len({r['pair_id'] for r in panel}),
                  input_images=len(machine),bulk_event_images=sum(bool(r.get('atom_bulk_yes_at')) for r in rows),
                  flow_versions=dict(Counter(str(r.get('ui_flow_version','missing')) for r in rows)),
                  atomic_answers_not_assumed_independent=True,negative_shared_probes_in_primary_scores=False,
                  held_out_template_claim=False,
                  input_splits=sorted({r.get('split','unspecified') for r in panel}),
                  small_single_reviewer_sample_not_confirmatory=True,
                  small_development_sample_not_confirmatory=any(r.get('split')=='development' for r in panel),
                  report_note='A/B variants and all models resampled together by pair_id; pair_clusters replaces prompt count in metric blocks')
    sources={'panel':a.panel,'identity':a.identity_map,'analysis_source':Path(__file__),
             'base_analysis_source':Path(__file__).with_name('analyze_geneval2_human_alignment.py'),
             'panel_validation_source':Path(__file__).with_name('prepare_geneval2_challenge.py')}
    report['input_hashes']={k:hashlib.sha256(v.read_bytes()).hexdigest() for k,v in sources.items()}
    report['review_export_sha256']=[hashlib.sha256(v.read_bytes()).hexdigest() for v in a.reviews]
    report['machine_evidence_sha256']={s:r['evidence_sha256'] for s,r in machine.items()}
    with a.output.open('x',encoding='utf-8') as f:json.dump(report,f,indent=2,ensure_ascii=False,allow_nan=False)
    print(json.dumps({'kind':report['kind'],'images':report['primary_pooled']['images'],'pair_clusters':report['primary_pooled']['pair_clusters']}))

if __name__=='__main__':main()
