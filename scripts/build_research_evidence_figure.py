"""Plot separate exploratory evidence panels; never pool cohorts or reference constructs."""
import argparse,hashlib,json,os
from pathlib import Path

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text(encoding='utf-8'))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['summary','pilot','development','reserved','bridge','output']:p.add_argument('--'+k,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists() or not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('fresh project Temp figure output required')
    a.output.mkdir(parents=True,exist_ok=False)
    os.environ['MPLCONFIGDIR']=str(a.output/'matplotlib-cache')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter,MultipleLocator
    summary=read(a.summary);bridge=read(a.bridge)
    docs=[read(a.pilot),read(a.development),read(a.reserved)]
    names=['Official pilot','Challenge development','Reserved objects']
    colors=['#335E91','#B76B32','#397B68']
    methods=['vqascore','tifa','soft_tifa_am']
    contrasts=['soft_tifa_gm_minus_'+m for m in methods]
    panels={'old_geneval':[], 'complexity':[], 'cohorts':[]}
    for s,name in [('sdv2_historical','SDv2'),('if_xl_historical','IF-XL'),('sdxl','SDXL'),('qwen_image','Qwen')]:
        r=bridge['by_source'][s]
        panels['old_geneval'].append({'source':name,'images':r['images'],'auto_rate':r['auto_accept_rate'],'human_rate':r['human_accept_rate']})
    for n,r in summary['by_atomicity'].items():
        models={('Qwen' if g.startswith('Qwen/') else 'SDXL'):v[n]['human_prompt_rate'] for g,v in summary['by_generator_atomicity'].items()}
        panels['complexity'].append({'atomicity':int(n),'images':r['images'],'human_yes':r['human_prompt_yes'],'pooled_rate':r['human_prompt_rate'],**models})
    for name,doc in zip(names,docs):
        r=doc['primary_pooled'];skills=doc['skills_descriptive_available_consensus_conditions']
        conditions=sum(v['conditions'] for v in skills.values());errors=sum(v['hard_judgment_errors'] for v in skills.values())
        panels['cohorts'].append({'name':name,'images':r['images'],'positives':r['positives'],'negatives':r['negatives'],
          'auroc':r['auroc'],'gm_differences':r['differences'],'intervals':r['bootstrap']['intervals_95_percentile'],
          'resampling_unit':r['bootstrap']['unit'],'conditions':conditions,'hard_disagreements':errors,'hard_disagreement_rate':errors/conditions})
    assert [(r['conditions'],r['hard_disagreements']) for r in panels['cohorts']]==[(940,85),(176,17),(176,30)]
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.titlesize':12,'axes.labelsize':10,
                         'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none','figure.facecolor':'white'})
    fig,axs=plt.subplots(2,2,figsize=(12.5,8.6))
    fig.subplots_adjust(left=.08,right=.98,top=.94,bottom=.18,hspace=.57,wspace=.29)
    ax=axs[0,0];xs=list(range(4))
    for x,r in zip(xs,panels['old_geneval']):ax.plot([x,x],[r['auto_rate'],r['human_rate']],color='#BAC2CD',lw=2,zorder=1)
    ax.plot(xs,[r['auto_rate'] for r in panels['old_geneval']],'o',color='#6B7785',label='Automatic')
    ax.plot(xs,[r['human_rate'] for r in panels['old_geneval']],'s',color=colors[0],label='Human reference')
    ax.set(xticks=xs,xticklabels=[r['source'] for r in panels['old_geneval']],ylim=(0,1.08),ylabel='Whole-image pass rate',title='A  Old GenEval: measurement mismatch')
    ax.yaxis.set_major_formatter(PercentFormatter(1));ax.yaxis.set_major_locator(MultipleLocator(.25));ax.grid(axis='y',alpha=.18)
    ax.legend(frameon=False,loc='lower right',fontsize=9)
    ax.text(0,-.24,'Bridge only: 6 images/source; no confidence interval',transform=ax.transAxes,fontsize=9,color='#535B64')
    ax=axs[0,1];levels=[r['atomicity'] for r in panels['complexity']]
    for key,color,style in [('pooled_rate','#222E3A','o-'),('Qwen',colors[0],'s--'),('SDXL',colors[1],'^--')]:
        ax.plot(levels,[r[key] for r in panels['complexity']],style,color=color,label='Pooled' if key=='pooled_rate' else key,markersize=4)
    ax.set(xticks=levels,ylim=(-.02,1.03),xlabel='Prompt atomicity (not question count)',ylabel='Human whole-prompt pass rate',title='B  GenEval2: compositional headroom')
    ax.yaxis.set_major_formatter(PercentFormatter(1));ax.yaxis.set_major_locator(MultipleLocator(.25));ax.grid(axis='y',alpha=.18);ax.legend(frameon=False,fontsize=9)
    ax.text(0,-.24,'8 prompts/level; 2 generators; descriptive, non-causal',transform=ax.transAxes,fontsize=9,color='#535B64')
    ax=axs[1,0]
    for j,r in enumerate(panels['cohorts']):
        for i,key in enumerate(contrasts):
            point=r['gm_differences'][key];lo,hi=r['intervals'][key];y=2-i+(j-1)*.20
            ax.errorbar(point,y,xerr=[[point-lo],[hi-point]],fmt='o',color=colors[j],markersize=4,capsize=3,label=r['name'] if i==0 else None)
    ax.axvline(0,color='#7B838D',lw=1,ls='--')
    ax.set(yticks=[2,1,0],yticklabels=['VQAScore','Hard TIFA','Soft AM'],ylim=(-.55,2.55),xlabel='GM minus comparator AUROC',title='C  Soft aggregation: uncertain added value')
    ax.grid(axis='x',alpha=.18)
    handles,labels=ax.get_legend_handles_labels()
    fig.legend(handles,labels,frameon=False,fontsize=9,loc='lower left',bbox_to_anchor=(.08,.073),ncol=3)
    ax=axs[1,1];rs=panels['cohorts']
    ax.bar(range(3),[r['hard_disagreement_rate'] for r in rs],color=colors,width=.55)
    for i,r in enumerate(rs):ax.text(i,r['hard_disagreement_rate']+.012,f"{r['hard_disagreements']}/{r['conditions']}",ha='center',fontsize=10)
    ax.set(xticks=[0,1,2],xticklabels=['Official pilot','Development','Reserved'],ylim=(0,.24),ylabel='Hard condition disagreement rate',title='D  Strong ranking can coexist with local errors')
    ax.yaxis.set_major_formatter(PercentFormatter(1));ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
    ax.text(.5,.22,'Reserved VQA / AM / GM AUROC = 1',ha='center',fontsize=9,color='#39434E')
    fig.text(.08,.025,'One reviewer throughout. Cohorts and constructs remain separate. Panel C: exploratory paired 95% bootstrap intervals;\n64 prompt clusters for the pilot, 7 pair clusters for each challenge cohort. Conditions are not independent observations.',fontsize=9,color='#454C55')
    for ext in ['png','svg']:fig.savefig(a.output/('evaluation-validity-pilot.'+ext),dpi=180)
    plt.close(fig)
    out={'scope':'verified_aggregate_exploratory_evidence_panels_no_private_labels','panels':panels,
      'source_sha256':{k:sha(getattr(a,k)) for k in ['summary','pilot','development','reserved','bridge']},
      'builder_sha256':sha(__file__),'matplotlib_version':matplotlib.__version__,
      'limitations':['one_reviewer','cohorts_not_pooled','different_reference_constructs','no_causal_time_or_complexity_claim','not_probability_calibration','conditions_not_independent']}
    with (a.output/'figure-data.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2,allow_nan=False)
    print(json.dumps({'passed':True,'cohorts':[(r['images'],r['hard_disagreements']) for r in rs],'figure_directory':str(a.output)}))

if __name__=='__main__':main()
