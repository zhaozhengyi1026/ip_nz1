"""Article-sized figures from existing public aggregates; no new analysis or labels."""
import argparse
import hashlib
import json
import math
import os
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if not args.output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('Use a new project Temp directory')
    args.output.mkdir(parents=True, exist_ok=False)
    os.environ['MPLCONFIGDIR'] = str(args.output / 'matplotlib-cache')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    import numpy as np
    plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8,
        'axes.titlesize': 8.5, 'axes.labelsize': 8, 'legend.fontsize': 7,
        'xtick.labelsize': 7.5, 'ytick.labelsize': 7.5,
        'axes.spines.top': False, 'axes.spines.right': False, 'svg.fonttype': 'none'})
    source = Path('research/artifacts')
    inputs = {}

    def read(name):
        path = source / name
        inputs[name] = hashlib.sha256(path.read_bytes()).hexdigest()
        return json.loads(path.read_text(encoding='utf-8'))

    def save(fig, name):
        for ext in ['svg', 'png']:
            fig.savefig(args.output / f'{name}.{ext}', dpi=220, facecolor='white')
        plt.close(fig)

    judges = ['earlier_qwen25_7b', 'recent_qwen3_8b']
    colors = ['#245f7f', '#be683a']
    d = read('geneval2_same_image_judge_shift_2026-11-07.json')
    fig = plt.figure(figsize=(6.5, 4.9), layout='constrained')
    gs = fig.add_gridspec(2, 2, height_ratios=[1.4, 1])
    methods = ['vqascore', 'tifa', 'soft_tifa_am', 'soft_tifa_gm']
    for j, title in enumerate(['A  Earlier judge', 'B  Newer judge']):
        ax = fig.add_subplot(gs[0, j])
        for offset, source_key, color, marker, label in [(-.1, 'sdxl', colors[0], 'o', 'SDXL: 2 positive / 62 negative'),
                (.1, 'qwen_image', colors[1], 's', 'Qwen: 22 positive / 42 negative')]:
            values = [d['points'][judges[j]][source_key]['auroc'][m] for m in methods]
            yy = np.arange(4)[::-1] + offset
            ax.scatter(values, yy, c=color, marker=marker, s=20, label=label)
        ax.set(yticks=[3, 2, 1, 0], yticklabels=['VQA', 'Hard TIFA', 'Soft AM', 'Soft GM'],
            xlabel='AUROC', xlim=(.65, 1.015), ylim=(-.5, 3.5), title=title)
        ax.grid(axis='x', alpha=.18)
        if j == 0:
            ax.legend(loc='lower left', bbox_to_anchor=(-.20, -.42), frameon=False)
    ax = fig.add_subplot(gs[1, :])
    keys = [judges[0] + '/I', judges[1] + '/I', 'earlier_minus_recent_I']
    values = [d['points'][judges[0]]['I'], d['points'][judges[1]]['I'], d['points']['earlier_minus_recent_I']]
    for y, key, val, color in zip([2, 1, 0], keys, values, [*colors, '#775482']):
        lo, hi = d['interaction_intervals'][key]
        ax.errorbar(val, y, xerr=[[val-lo], [hi-val]], fmt='o', capsize=3, color=color, markersize=4)
    ax.axvline(0, color='gray', lw=.8, ls='--')
    ax.set(yticks=[2, 1, 0], yticklabels=['Earlier I', 'Newer I', 'Earlier - newer I'],
        title='C  Generator-source interaction: paired 95% intervals',
        xlabel='Difference in AUROC differences', ylim=(-.5, 2.5), xlim=(-.43, .20))
    save(fig, 'judges')

    d = read('geneval2_budget_audit_2026-11-08.json')['pools']['primary128']
    fig, axs = plt.subplots(2, 1, figsize=(6.5, 4.9), layout='constrained')
    methods = ['disagreement', 'low_vqa', 'low_gm', 'raw_gap', 'rank_gap', 'random']
    x = np.arange(6)
    for j, judge in enumerate(judges):
        cell = d['points'][judge + '/0.1']
        values = [cell['methods'][m].get('captured', cell['methods'][m].get('expected_captured')) for m in methods]
        pos = x + (j-.5)*.35
        axs[0].bar(pos, values, .35, color=colors[j], label=['Earlier: 21 errors', 'Newer: 17 errors'][j])
        for xx, v in zip(pos, values):
            axs[0].text(xx, v+.15, f'{v:g}' if float(v).is_integer() else f'{v:.2f}', ha='center', fontsize=7)
    axs[0].set(xticks=x, xticklabels=['D', 'Low VQA', 'Low GM', 'Raw gap', 'Midrank gap', 'Random'],
        ylim=(0, 15), ylabel='Disagreements found', title='A  Discovery with 13 reviews')
    axs[0].legend(frameon=False, loc='upper left', ncol=2)
    labels = []
    for j, judge in enumerate(judges):
        for k, method in enumerate(['raw_gap', 'rank_gap']):
            key = method + '_minus_disagreement'
            val = d['points'][judge + '/0.1']['contrasts'][key]['recall']*100
            lo, hi = [100*v for v in d['bootstrap']['intervals'][judge + '/0.1/contrast/' + key + '/recall']]
            yy = 3-(2*j+k)
            axs[1].errorbar(val, yy, xerr=[[val-lo], [hi-val]], fmt='o', color=colors[j], capsize=3)
            labels.append(['Earlier', 'Newer'][j] + ': ' + ['raw - D', 'rank - D'][k])
    axs[1].axvline(0, color='gray', ls='--', lw=.8)
    axs[1].set(yticks=[3, 2, 1, 0], yticklabels=labels, ylim=(-.5, 3.5),
        xlabel='Recall difference (percentage points)', title='B  Paired exploratory 95% bootstrap intervals')
    save(fig, 'discovery')

    d = read('geneval_score_correction_2026-11-08.json')
    fig, axs = plt.subplots(2, 2, figsize=(6.5, 5.25))
    fig.subplots_adjust(left=.09, right=.985, top=.95, bottom=.20, hspace=.63, wspace=.34)
    methods = ['uncorrected', 'uniform_human', 'uniform_residual', 'hybrid_gap', 'targeted_replace_only']
    names = ['Uncorrected', 'Human mean', 'Residual', 'Hybrid', 'Replacement (biased)']
    cols = ['#38464e', '#91a5b0', '#167e7d', '#be683a', '#8875a8']
    for ax, dataset, variant, budgets, title in [(axs[0, 0], 'geneval2', 'recent_gm', [4,7,13], 'A  GenEval2 / newer GM'),
            (axs[0, 1], 'old_geneval', 'official', [2,3,5], 'B  Original GenEval')]:
        cells = sorted([c for c in d['macro_comparisons'] if c['dataset']==dataset and c['variant']==variant], key=lambda c:c['fraction'])
        for method, name, col in zip(methods, names, cols):
            key = 'hybrid_reject' if dataset=='old_geneval' and method=='hybrid_gap' else method
            ax.plot(budgets, [100*math.sqrt(c['equal_source_macro_mse'][key]) for c in cells],
                color=col, label=name, marker='o', ms=3, lw=1.3, ls='--' if method=='targeted_replace_only' else '-')
        ax.set(xticks=budgets, xlabel='Reviews per source', ylabel='Macro RMSE (pp)', title=title, ylim=(0, None))
        ax.grid(axis='y', alpha=.18)
    fig.legend(*axs[0, 0].get_legend_handles_labels(), frameon=False, loc='lower center', bbox_to_anchor=(.5,.015), ncol=3, fontsize=7)
    selected = {(r['source'],r['method']):r for r in d['designs'] if r['dataset']=='geneval2' and r['variant']=='recent_gm' and r['fraction']==.1}
    sources = ['sdxl','qwen_image']
    for k, (method, interval, col) in enumerate([('uniform_residual','approx_t',cols[2]), ('hybrid_gap','approx_t',cols[3]), ('uniform_residual','conservative_hoeffding',cols[1])]):
        pos=np.arange(2)+(k-1)*.26
        for ax, metric in [(axs[1,0],'coverage'),(axs[1,1],'mean_width')]:
            vals=[100*selected[(s,method)][interval][metric] for s in sources]
            ax.bar(pos, vals, .26, color=col)
            for xx,v in zip(pos,vals):ax.text(xx,v+1,f'{v:.1f}',ha='center',fontsize=6.8)
    for ax,title,ylabel in [(axs[1,0],'C  Nominal 95% coverage','Replay coverage (%)'),(axs[1,1],'D  Mean interval width','Interval width (pp)')]:
        ax.set(xticks=[0,1],xticklabels=['SDXL','Qwen'],title=title,ylabel=ylabel,ylim=(0,115))
    axs[1,0].axhline(95,color='gray',ls='--',lw=.8)
    fig.text(.12,.13,'C/D: green = t, residual; orange = t, hybrid; gray = conservative, both.',fontsize=7)
    save(fig,'correction')

    d = read('geneval_budget_feasibility_2026-11-08.json')
    scopes={s['source']:s for s in d['primary_budget_curves']}
    fig,axs=plt.subplots(2,2,figsize=(6.5,5.25))
    fig.subplots_adjust(left=.09,right=.985,top=.95,bottom=.19,hspace=.65,wspace=.34)
    methods=['uniform_human','uniform_residual','hybrid_gap']
    names=['Human mean','Residual','Hybrid']
    cols=['#91a5b0','#167e7d','#be683a']
    for ax,source_key,title in [(axs[0,0],'sdxl','A  SDXL: oracle risk'),(axs[0,1],'qwen_image','B  Qwen: oracle risk')]:
        for method,name,col in zip(methods,names,cols):
            profile=next(m for m in scopes[source_key]['methods'] if m['method']==method)['profile']
            ax.plot([v['budget'] for v in profile],[100*v['oracle_rmse'] for v in profile],color=col,label=name,lw=1.3)
        for yy,ls in [(2,'--'),(5,':')]:ax.axhline(yy,color='gray',ls=ls,lw=.7)
        ax.set(title=title,xlabel='Reviews per source',ylabel='Oracle RMSE (pp)',xlim=(2,64),ylim=(0,None))
    groups=[('sdxl',.05),('qwen_image',.05),('sdxl',.02),('qwen_image',.02)]
    for j,method in enumerate(methods):
        vals=[]
        for source_key,eps in groups:
            goal=next(g for g in next(m for m in scopes[source_key]['methods'] if m['method']==method)['goals'] if g['epsilon']==eps)
            vals.append(goal['oracle_rmse_budget']['stable'])
        pos=np.arange(4)+(j-1)*.25
        axs[1,0].bar(pos,vals,.25,color=cols[j])
        for xx,v in zip(pos,vals):axs[1,0].text(xx,v+1,str(v),ha='center',fontsize=6.8)
    cases=[('oracle_rmse_budget','Oracle',cols[1]),('range_bound_rmse_sufficient_budget','Range RMSE','#91a5b0'),('interval_halfwidth_sufficient_budget','CI width','#8875a8')]
    for j,(key,name,col) in enumerate(cases):
        vals=[]
        for source_key,eps in groups:
            goal=next(g for g in next(m for m in scopes[source_key]['methods'] if m['method']=='uniform_residual')['goals'] if g['epsilon']==eps)
            vals.append(goal[key]['stable'])
        pos=np.arange(4)+(j-1)*.25
        axs[1,1].bar(pos,vals,.25,color=col,label=name)
        for xx,v in zip(pos,vals):axs[1,1].text(xx,v+1,str(v),ha='center',fontsize=6.8)
    for ax,title in [(axs[1,0],'C  Oracle budgets'),(axs[1,1],'D  Uniform-residual planning')]:
        ax.set(xticks=np.arange(4),xticklabels=['SDXL\n5 pp','Qwen\n5 pp','SDXL\n2 pp','Qwen\n2 pp'],
            title=title,ylabel='Reviews per source',ylim=(0,72))
    fig.legend(*axs[0,1].get_legend_handles_labels(),frameon=False,loc='lower center',bbox_to_anchor=(.5,.065),ncol=3,fontsize=7)
    fig.legend(*axs[1,1].get_legend_handles_labels(),frameon=False,loc='lower center',bbox_to_anchor=(.5,.015),ncol=3,fontsize=7)
    save(fig,'budgets')
    outputs={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.output.iterdir() if p.is_file()}
    (args.output/'receipt.json').write_text(json.dumps({'input_aggregate_sha256':inputs,'outputs_sha256':outputs,
        'script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'new_analysis':False,'no_individual_labels_read':True},indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'figures':4,'output':str(args.output)}))


if __name__=='__main__':
    main()
