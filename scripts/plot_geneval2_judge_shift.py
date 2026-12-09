"""Plot matched-source fixed-judge evidence without disclosing individual labels."""
import argparse,json,hashlib,os
from pathlib import Path
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--analysis',type=Path,required=True);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists() or not a.output.resolve().is_relative_to(Path('Temp').resolve()):raise ValueError('fresh project Temp figure path required')
    a.output.mkdir(parents=True,exist_ok=False);os.environ['MPLCONFIGDIR']=str(a.output/'matplotlib-cache')
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    d=json.loads(a.analysis.read_text());points=d['points'];boot=d['bootstrap']
    judges=['earlier_qwen25_7b','recent_qwen3_8b'];names=['Qwen2.5-VL-7B','Qwen3-VL-8B']
    methods=['vqascore','tifa','soft_tifa_am','soft_tifa_gm'];labels=['VQAScore','Hard TIFA','Soft AM','Soft GM']
    plt.rcParams.update({'font.family':'DejaVu Sans','font.size':10,'axes.spines.top':False,'axes.spines.right':False,'svg.fonttype':'none'})
    fig,axs=plt.subplots(1,3,figsize=(14.6,5.1),gridspec_kw={'width_ratios':[1,1,1.3]})
    fig.subplots_adjust(left=.08,right=.98,top=.86,bottom=.24,wspace=.36)
    for i,(judge,name) in enumerate(zip(judges,names)):
        ax=axs[i]
        for source,color,offset,marker in [('sdxl','#657A92',-.12,'o'),('qwen_image','#BD7137',.12,'s')]:
            r=points[judge][source];xs=[r['auroc'][m] for m in methods];ys=[3-j+offset for j in range(4)]
            ax.scatter(xs,ys,s=30,color=color,marker=marker,label=('SDXL' if source=='sdxl' else 'Qwen-Image')+f" ({r['positives']}+/{r['negatives']}−)")
            for x,y in zip(xs,ys):
                if x is not None:ax.text(x+.025,y,f'{x:.3f}',va='center',fontsize=8,color=color)
        ax.set(yticks=[3,2,1,0],yticklabels=labels,xlim=(0,1.15),xticks=[0,.25,.5,.75,1.],ylim=(-.5,3.5),xlabel='AUROC (point estimates)',title=('A  ' if i==0 else 'B  ')+name)
        ax.grid(axis='x',alpha=.18);ax.legend(frameon=False,fontsize=8,loc='lower left',bbox_to_anchor=(-.05,-.26))
    ax=axs[2];keys=[judges[0]+'/I',judges[1]+'/I','earlier_minus_recent_I']
    texts=['Earlier judge I','Recent judge I','Earlier − recent I']
    values=[points[judges[0]]['I'],points[judges[1]]['I'],points['earlier_minus_recent_I']]
    colors=['#397B68','#335E91','#8D5C82']
    for y,(key,value,color) in enumerate(zip(keys,values,colors)):
        interval=boot['intervals_95_percentile'][key]
        if value is None:ax.text(0,2-y,'Undefined',va='center');continue
        if interval is not None:
            lo,hi=interval;ax.plot([lo,hi],[2-y,2-y],color=color,lw=2);ax.plot([lo,hi],[2-y,2-y],'|',color=color,markersize=8)
        ax.plot(value,2-y,'o',color=color,markersize=5)
    ax.axvline(0,color='#8D949C',ls='--',lw=1)
    ax.set(yticks=[2,1,0],yticklabels=texts,ylim=(-.5,2.5),xlabel='Difference in AUROC differences',title='C  Generator-source interaction')
    ax.grid(axis='x',alpha=.18)
    fig.text(.08,.055,'I = (GM − VQA) on Qwen-Image minus (GM − VQA) on SDXL. Panel C: exploratory paired 95% bootstrap intervals.\nSame 128 images, 64 prompt clusters, one reviewer. No causal time or calibrated-probability claim; SDXL has only two positive images.',fontsize=9,color='#414A55')
    for ext in ['png','svg']:fig.savefig(a.output/('judge-shift-same-images.'+ext),dpi=180)
    plt.close(fig)
    aggregate={'scope':'same128_fixed_judge_comparison_aggregate_not_time_causal','points':points,
      'interaction_intervals':{k:boot['intervals_95_percentile'][k] for k in keys},
      'interaction_valid_replicates':{k:boot['valid_replicates'][k] for k in keys},
      'source_analysis_sha256':sha(a.analysis),'builder_sha256':sha(__file__),'one_reviewer':True,
      'no_new_human_labels':True,'individual_labels_not_included':True}
    with (a.output/'figure-data.json').open('x') as f:json.dump(aggregate,f,indent=2,allow_nan=False)
    print(json.dumps({'passed':True,'output':str(a.output)}))
if __name__=='__main__':main()
