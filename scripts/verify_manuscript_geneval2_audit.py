"""Verify the dated English paper's tables and key claims against frozen aggregates.

This is a document consistency check, not new statistical analysis or a validation
of human labels. Private labels and logits are never opened.
"""
import argparse
import hashlib
import json
import math
import re
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    source = Path('research/manuscript_geneval2_audit_2026-11-08.md')
    text = source.read_text(encoding='utf-8')
    inputs = {}
    checks = []

    def read(name):
        p = Path('research/artifacts') / name
        inputs[name] = hashlib.sha256(p.read_bytes()).hexdigest()
        return json.loads(p.read_text(encoding='utf-8'))

    def check(ok, context):
        if not ok:
            raise AssertionError(context)
        checks.append(context)

    def table(marker):
        after = text.split('**Table '+marker+'.', 1)[1]
        lines = []
        started = False
        for line in after.splitlines():
            if line.startswith('|'):
                started = True
                lines.append([s.strip() for s in line.strip('|').split('|')])
            elif started:
                break
        return lines[2:]

    def equals(row, expected, context):
        check(len(row) == len(expected), context + ': cell count')
        for j, (observed, wanted) in enumerate(zip(row, expected)):
            check(observed == wanted, f'{context}: column {j+1}: {wanted}')

    old = read('original_geneval_96_results_2026-11-08.json')
    for row, (name,key) in zip(table('2'), [('Historical SD-v2','sdv2_historical'),('Historical IF-XL','if_xl_historical'),('SDXL','sdxl'),('Qwen-Image','qwen_image')]):
        s=old['by_source'][key]
        equals(row,[name,str(s['auto_accepts']),str(s['human_accepts']),str(s['fp']),str(s['fn']),f"{100*s['signed_bias_six_category_equal_weight']:.2f}"], 'Table 2 '+key)
    check(old['overall']['images']==96 and old['overall']['human_accepts']==71 and old['overall']['auto_accepts']==61,'Original counts')
    shift=read('geneval2_same_image_judge_shift_2026-11-07.json')
    methods=['vqascore','tifa','soft_tifa_am','soft_tifa_gm']
    for row,key in zip(table('3'),methods):
        for cell,scope in zip(row[1:],['pooled','sdxl','qwen_image']):
            check(cell==f"{shift['points']['recent_qwen3_8b'][scope]['auroc'][key]:.6f}",'Table 3 '+scope+'/'+key)
    for row,scope in zip(table('A1'),['sdxl','qwen_image']):
        for cell,key in zip(row[1:],methods):
            check(cell==f"{shift['points']['earlier_qwen25_7b'][scope]['auroc'][key]:.6f}",'Table A1 '+scope+'/'+key)
    cohorts=read('evaluation_validity_panels_2026-11-07.json')['panels']['cohorts']
    for cohort in cohorts:
        for key in methods:
            check(f"{cohort['auroc'][key]:.6f}" in text,'Cohort AUROC '+cohort['name']+'/'+key)
    for interval in cohorts[0]['intervals'].values():
        check(f'[{interval[0]:.6f}, {interval[1]:.6f}]' in text,'Core paired interval')
    audit=read('geneval2_budget_audit_2026-11-08.json')
    judges=['earlier_qwen25_7b','recent_qwen3_8b']
    for row,key in zip(table('4'),['disagreement','low_vqa','low_gm','raw_gap','rank_gap','random']):
        cells=[audit['pools']['primary128']['points'][j+'/0.1']['methods'][key] for j in judges]
        expected=[str(c['captured']) if key!='random' else f"{c['expected_captured']:.2f}" for c in cells]
        shared=[str(c['shared_captured']) if key!='random' else f"{c['expected_shared_captured']:.2f}" for c in cells]
        equals(row[1:],expected+[' / '.join(shared)],'Table 4 '+key)
    for row,(pool,judge) in zip(table('A2'),[(p,j) for p in ['primary128','without_bulk113'] for j in judges]):
        for cell,method in zip(row[1:],['disagreement','raw_gap','rank_gap']):
            expected=' / '.join(str(audit['pools'][pool]['points'][judge+'/'+str(f)]['methods'][method]['captured']) for f in [.05,.1,.2])
            check(cell==expected,'Table A2 '+pool+'/'+judge+'/'+method)
    corr=read('geneval_score_correction_2026-11-08.json')
    variants=[('old_geneval','official'),('geneval2','earlier_vqa'),('geneval2','earlier_gm'),('geneval2','recent_vqa'),('geneval2','recent_gm')]
    for row,(dataset,variant) in zip(table('5'),variants):
        s=next(c for c in corr['macro_comparisons'] if c['dataset']==dataset and c['variant']==variant and c['fraction']==.1)
        cols=['uncorrected','uniform_human','uniform_residual','hybrid_reject' if dataset=='old_geneval' else 'hybrid_gap','targeted_replace_only']
        for cell,key in zip(row[1:],cols):
            check(cell==f"{100*math.sqrt(s['equal_source_macro_mse'][key]):.2f}",'Table 5 '+variant+'/'+key)
    primary=next(c['equal_source_macro_mse'] for c in corr['macro_comparisons'] if c['dataset']=='geneval2' and c['variant']=='recent_gm' and c['fraction']==.1)
    ratio=100*(primary['hybrid_gap']/primary['uniform_residual']-1)
    check(f'{ratio:.2f}%' in text,'Primary relative MSE increase')
    for s in corr['designs']:
        if s['dataset']=='geneval2' and s['variant']=='recent_gm' and s['fraction']==.1 and s['method'] in ['uniform_residual','hybrid_gap']:
            check(f"{100*s['approx_t']['coverage']:.2f}%" in text,'Primary interval coverage '+s['source']+'/'+s['method'])
    planning=read('geneval_budget_feasibility_2026-11-08.json')
    for row,(eps,source_key) in zip(table('6'),[(e,s) for e in [.05,.02] for s in ['sdxl','qwen_image']]):
        scope=next(s for s in planning['scopes'] if s['dataset']=='geneval2' and s['variant']=='recent_gm' and s['source']==source_key)
        for cell,method in zip(row[2:],['uniform_human','uniform_residual','hybrid_gap']):
            goal=next(g for g in next(m for m in scope['methods'] if m['method']==method)['goals'] if g['epsilon']==eps)
            check(cell==str(goal['oracle_rmse_budget']['stable']),'Table 6 '+str(eps)+'/'+source_key+'/'+method)
    mechanism=read('geneval2_gap_mechanism_2026-11-08.json')
    controls=[mechanism['pools']['primary128'][j]['posthoc_controls'] for j in judges]
    check([c['yes_then_low_gm']['captured'] for c in controls]==[13,12],'Directional control counts')
    check([c['hard_conflict']['captured'] for c in controls]==[7,11],'Hard conflict counts')
    links=[]
    for target in re.findall(r'!?\[[^\]]*\]\(([^)]+)\)',text):
        if target.startswith('https://'):
            links.append(target)
        else:
            check((source.parent/target.split('#')[0]).is_file(),'Local link '+target)
    # Upstream files are citations, not vendored release inputs.
    upstream_files = {'evaluation.py', 'soft_tifa_analysis.py'}
    pin = 'https://github.com/facebookresearch/GenEval2/tree/a6e82d2289e8d418f27f0adee77908b07060eea3'
    for filename in re.findall(r'`([^`]+\.(?:json|py|md))`',text):
        if filename in upstream_files:
            check(pin in links, 'Pinned upstream citation: '+filename)
        else:
            candidates=[Path(filename),source.parent/filename,source.parent/'artifacts'/filename]
            check(any(p.is_file() for p in candidates),'Evidence/code exists: '+filename)
    cited={int(v) for v in re.findall(r'\[(\d+)\]',text)}
    check(cited==set(range(1,12)),'All eleven references are cited')
    check(len(re.findall(r'^!\[Figure [1-4]\.',text,re.M))==4,'Four numbered figure captions')
    check(not re.search(r'\b(?:TODO|TBD|FIXME)\b',text),'No unfinished placeholders')
    check('one actual reviewer' in text and '74.82%' in text and 'not a necessary lower bound' in text,'Core reporting boundaries present')
    report={'passed':True,'checks':len(checks),'scope':'document consistency against public aggregates; not reference validation',
        'source_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),'input_sha256':inputs,
        'external_reference_links':links,'private_data_read':False,
        'word_count_including_tables_references_appendices':len(text.split()),'check_details':checks}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x',encoding='utf-8') as handle:
        json.dump(report,handle,indent=2)
    print(json.dumps({k:report[k] for k in ['passed','checks','word_count_including_tables_references_appendices','private_data_read']}))


if __name__=='__main__':
    main()
