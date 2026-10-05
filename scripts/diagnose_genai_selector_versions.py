"""Post-result development diagnostic; retain original alpha and frozen selector."""
import argparse
import json
import math
from pathlib import Path

from evaluate_audit_selection import read_unique, evaluate
from matched_resource_bootstrap import Context
from select_for_audit import select
from run_genai_cost_pilot import sha
from evaluate_genai_development_pilot import LABELS


def versions(rows, budget):
    original = {name: select(rows, method, budget, 6910, .25)
                for name, method in (('original_D', 'disagreement'), ('original_L', 'discrepancy'),
                                     ('original_combined_rank', 'combined'))}
    failed = [r['sample_id'] for r in original['original_D'] if r['selection_stratum']=='atomic_failure']
    available = [r for r in rows if r['atomic_failure']=='false']
    raw = lambda r: .25*float(r['disagreement'])+.75*float(r['discrepancy'])
    stratified_raw = [r['sample_id'] for r in sorted(available,key=lambda r:(-raw(r),r['sample_id']))[:budget-len(failed)]] + failed
    global_scores = lambda r: .25*float(r['disagreement'])+.75*float(r['L'])
    return ({name:[r['sample_id'] for r in chosen] for name,chosen in original.items()} |
            dict(stratified_raw=stratified_raw,
                 global_raw=[r['sample_id'] for r in sorted(rows,key=lambda r:(-global_scores(r),r['sample_id']))[:budget]],
                 global_D=[r['sample_id'] for r in sorted(rows,key=lambda r:(-float(r['disagreement']),r['sample_id']))[:budget]])), failed


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--signals-dir',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--report',type=Path,required=True)
    args=parser.parse_args()
    if args.report.exists(): raise FileExistsError('no diagnostic report overwrite')
    selector_sha=sha('scripts/select_for_audit.py')
    if selector_sha!='498ea7b096971e07c65876be21072b4ce975a04c4c7b3875d24b1dee867acb5b':
        raise ValueError('original formal selector source changed')
    receipt=json.loads((args.signals_dir/'receipt.json').read_text())
    if (receipt['human_labels_read'] is not False or receipt['Q_refitted'] is not False
            or receipt['source_sha256']!=sha('scripts/build_genai_pilot_signals.py')):
        raise ValueError('fixed label-free signals required')
    for name,field in [('signals.csv','signals_sha256'),('selections.json','selections_sha256')]:
        if sha(args.signals_dir/name)!=receipt[field]: raise ValueError('signal inputs changed')
    manifest_path=Path('research/artifacts/genai_cost_pilot_manifest_2026-10-05.csv')
    if sha(manifest_path)!=receipt['manifest_sha256']: raise ValueError('manifest changed')
    manifest=read_unique(manifest_path); signals=read_unique(args.signals_dir/'signals.csv')
    if signals.keys()!=manifest.keys() or len(signals)!=384: raise ValueError('fixed pilot membership required')
    rows=[]
    for identity in manifest:
        row=dict(signals[identity]); available=row['atomic_available']=='True'
        row.update(audited_score=row['Q'], disagreement=row['D'],
                   discrepancy=row['L'] if available else '', atomic_failure='false' if available else 'true')
        rows.append(row)
    configurations=[]
    for fraction in (.05,.10,.20):
        for rounding in ('matched_pilot_round','original_formal_ceil'):
            budget=int(384*fraction+.5) if rounding=='matched_pilot_round' else math.ceil(384*fraction)
            chosen,failed=versions(rows,budget)
            configurations.append(dict(fraction=fraction,rounding=rounding,budget=budget,
                                       failure_stratum_budget=len(failed),methods=chosen))
    args.output.mkdir(parents=True,exist_ok=False)
    with (args.output/'selections.json').open('x') as handle:
        json.dump(dict(human_labels_read=False,alpha=.25,configurations=configurations),handle,indent=2)
    # Rankings saved before this diagnostic accesses the development labels;
    # the broader pilot outcomes were already exposed, so this is not blind confirmation.
    normalization=json.loads(Path('research/artifacts/genai_development_reference_normalization_2026-10-05.json').read_text())
    if sha(LABELS)!=normalization['private_labels_sha256']: raise ValueError('development labels changed')
    all_labels=read_unique(LABELS)
    labels={r['sample_id']:all_labels[r['sample_id']] for r in rows}
    features={r['sample_id']:r for r in rows}
    for identity,row in features.items():
        for field in ('prompt_group','generator'):
            if row[field]!=labels[identity][field] or row[field]!=manifest[identity][field]:
                raise ValueError('diagnostic identity mismatch')
    context=Context(features,labels)
    results=[]
    for config in configurations:
        chosen=config['methods']; observed,sampled=context.selections(chosen)
        endpoints={name:evaluate(features,labels,{k:{} for k in ids},.25,.10) for name,ids in chosen.items()}
        contrasts={a+' minus '+b:context.contrast(observed,sampled,a,b) for a,b in
                   [('original_combined_rank','original_D'),('original_combined_rank','original_L'),
                    ('original_combined_rank','global_raw'),('stratified_raw','global_raw')]}
        results.append({k:v for k,v in config.items() if k!='methods'} |
                       dict(endpoints=endpoints,contrasts=contrasts))
    report=dict(status='post_pilot_result_development_selector_definition_diagnostic',alpha=.25,
                labels_previously_exposed=True,reserve_labels_read=False,compute_cost_matched=False,
                original_selector_sha256=selector_sha,manifest_order_preserved=True,
                original_formal_rounding='ceil',pilot_rounding='int(N*f+.5)',
                configurations=results,selection_sha256=sha(args.output/'selections.json'),
                signal_receipt_sha256=sha(args.signals_dir/'receipt.json'),source_sha256=sha(Path(__file__)))
    with args.report.open('x',encoding='utf-8',newline='\n') as handle: json.dump(report,handle,indent=2)
    primary=next(r for r in results if r['fraction']==.1 and r['rounding']=='matched_pilot_round')
    print(json.dumps(primary))


if __name__=='__main__':main()
