"""Aggregate figure for the frozen original-GenEval 96-image single-reviewer pilot."""
import argparse,json,hashlib,os
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--analysis',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists() or not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('fresh project Temp output required')
    data=json.loads(a.analysis.read_text())
    assert data['input_images']==96 and data['input_prompt_clusters']==24 and data['reviewer_count']==1
    a.output.mkdir(parents=True);os.environ['MPLCONFIGDIR']=str(a.output/'matplotlib-cache')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from matplotlib.ticker import PercentFormatter,MultipleLocator
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':11,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    sources=['sdv2_historical','if_xl_historical','sdxl','qwen_image'];labels=['SDv2\nhistorical','IF-XL\nhistorical','SDXL','Qwen']
    categories=['single_object','two_object','counting','colors','position','color_attr']
    catlabels=['One\nobject','Two\nobjects','Counting','Colors','Position','Color\nbinding']
    fig,axs=plt.subplots(1,3,figsize=(15.8,5),gridspec_kw={'width_ratios':[1.2,1,1.25]})
    fig.subplots_adjust(left=.065,right=.985,bottom=.26,top=.85,wspace=.52)
    ax=axs[0];xs=range(4);width=.34
    for shift,key,color,name in [(-width/2,'auto_accepts','#8595A6','Automatic'),(width/2,'human_accepts','#2F6899','Human reference')]:
        values=[data['by_source'][s][key] for s in sources]
        bars=ax.bar([x+shift for x in xs],[v/24 for v in values],width=width,color=color,label=name)
        for bar,n in zip(bars,values):ax.text(bar.get_x()+bar.get_width()/2,bar.get_height()+.025,str(n),ha='center',fontsize=9)
    ax.set(xticks=list(xs),xticklabels=labels,ylim=(0,1.18),ylabel='Whole-image pass rate',title='A  Automatic and human judgments')
    ax.yaxis.set_major_formatter(PercentFormatter(1));ax.yaxis.set_major_locator(MultipleLocator(.25));ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True)
    ax.legend(frameon=False,fontsize=8,loc='upper left')
    ax=axs[1];keys=['qwen_minus_sdv2','qwen_minus_if_xl']
    for i,key in enumerate(keys):
        point=data['contrasts_six_category_equal_weight'][key];lo,hi=data['bootstrap']['intervals_95_percentile'][key]
        ax.plot([lo,hi],[1-i,1-i],color='#557A9B',lw=2);ax.plot([lo,hi],[1-i,1-i],'|',color='#557A9B',markersize=9)
        ax.plot(point,1-i,'o',color='#2F6899',markersize=5)
    ax.axvline(0,color='#8D949C',ls='--',lw=1)
    ax.set(yticks=[1,0],yticklabels=['Qwen − SDv2','Qwen − IF-XL'],ylim=(-.55,1.55),xlim=(-.35,.26),xlabel='Difference in signed bias',title='B  Paired source contrasts')
    ax.xaxis.set_major_locator(MultipleLocator(.1));ax.grid(axis='x',alpha=.16)
    ax=axs[2];fp=[data['by_category'][c]['fp'] for c in categories];fn=[data['by_category'][c]['fn'] for c in categories]
    ax.bar(range(6),fp,width=.58,color='#8595A6',label='FP: auto pass / human fail')
    ax.bar(range(6),fn,bottom=fp,width=.58,color='#B66E38',label='FN: auto fail / human pass')
    for i,(f,n) in enumerate(zip(fp,fn)):
        if f+n:ax.text(i,f+n+.12,str(f+n),ha='center',fontsize=9)
    ax.set(xticks=list(range(6)),xticklabels=catlabels,ylim=(0,5.7),ylabel='Disagreement images (16 images/task)',title='C  Whole-image disagreement by task')
    ax.yaxis.set_major_locator(MultipleLocator(1));ax.grid(axis='y',alpha=.16);ax.set_axisbelow(True);ax.legend(frameon=False,fontsize=7.5,loc='upper left')
    fig.text(.065,.05,'Panel A labels: pass counts, 24 images/source. b = automatic − human; panel B shows b(Qwen) − b(historical).\nExploratory paired 95% intervals: 2,000 draws, 24 prompt clusters, four per category, all four sources kept together. One reviewer; no causal time claim.',fontsize=9,color='#424C57')
    for ext in ['png','svg']:fig.savefig(a.output/('original-geneval-96.'+ext),dpi=180)
    plt.close(fig)
    fields=['images','definite_reference','unresolved','tp','tn','fp','fn','auto_accepts','human_accepts','auto_accept_rate','human_accept_rate','agreement','signed_bias_six_category_equal_weight']
    aggregate={'scope':'original_geneval_96_image_single_reviewer_exploratory_aggregate','overall':data['overall_descriptive'],
      'by_source':{s:{k:data['by_source'][s][k] for k in fields} for s in sources},'by_category':data['by_category'],
      'contrasts':data['contrasts_six_category_equal_weight'],'bootstrap':data['bootstrap'],
      'input_images':96,'prompt_clusters':24,'individual_labels_not_included':True,
      'analysis_sha256':sha(a.analysis),'plotter_sha256':sha(__file__),'reference_protocol_sha256':data['reference_protocol_sha256']}
    with (a.output/'figure-data.json').open('x') as f:json.dump(aggregate,f,indent=2,allow_nan=False)
    print(json.dumps({'passed':True,'output':str(a.output)}))
if __name__=='__main__':main()
