"""Plot every pre-fixed cached-resource contrast, including negative intervals."""
import argparse
import hashlib
import json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

ROOT=Path(__file__).resolve().parents[1]


def points(report):
    cells=report['all_54_cells']
    expected={(b,f,p,h) for b in ('hot','cold') for f in (.25,.5,1.)
        for p in ('all','test_seen_generators','test_heldout_generator') for h in (.05,.1,.2)}
    result={}
    for cell in cells:
        boundary,fraction=cell['config'].split('/')
        key=(boundary,float(fraction),cell['pool'],cell['human_fraction'])
        if key in result or key not in expected:raise ValueError('duplicate/invalid figure cell')
        metric=cell['contrasts']['combined_atomic minus combined_extra']['metrics']['error_recall']
        if metric['ci95_low'] is None or metric['ci95_high'] is None or metric['ci95_low']>metric['ci95_high']:
            raise ValueError('missing/invalid interval')
        result[key]=metric
    if set(result)!=expected or len(cells)!=54:raise ValueError('incomplete cost grid')
    return result


def main():
    p=argparse.ArgumentParser();p.add_argument('--output-dir',type=Path,required=True);args=p.parse_args()
    name='matched_cached_resource_contrasts_2026-10-04'
    outputs=[args.output_dir/(name+s) for s in ('.png','.svg','.provenance.json')]
    if any(p.exists() for p in outputs):raise FileExistsError('use a fresh output directory')
    source=ROOT/'research/artifacts/matched_resource_performance_2026-10-04.json'
    validation=ROOT/'research/artifacts/matched_resource_independent_check_2026-10-04.json'
    digest=hashlib.sha256(source.read_bytes()).hexdigest()
    gate=json.loads(validation.read_text())
    if gate['passed'] is not True or gate['evaluation_sha256']!=digest:raise ValueError('independently verified input required')
    data=points(json.loads(source.read_text()))
    plt.rcParams.update({'svg.hashsalt':'ip-nz1-matched-cached-v1','font.family':'DejaVu Sans','font.size':9})
    fig,axes=plt.subplots(2,3,figsize=(12,7),sharex=True,sharey=True)
    colors=['#7c3aed','#0369a1','#b45309']
    pools=[('all','All images (2600)'),('test_seen_generators','Seen generators (2000)'),
           ('test_heldout_generator','Held-out generator (600)')]
    lower=min(v['ci95_low'] for v in data.values())*100
    upper=max(v['ci95_high'] for v in data.values())*100
    for row,boundary in enumerate(('hot','cold')):
        for column,(pool,title) in enumerate(pools):
            axis=axes[row,column]
            axis.axhline(0,color='#64748b',linewidth=1,linestyle='--')
            for index,(human,color) in enumerate(zip((.05,.1,.2),colors)):
                fractions=[.25,.5,1.];values=[data[(boundary,f,pool,human)] for f in fractions]
                xs=[f+(index-1)*.015 for f in fractions]
                ys=[v['difference_a_minus_b']*100 for v in values]
                # Plot asymmetric intervals independently of the observed center:
                # percentile intervals need not contain a point estimate.
                axis.plot(xs,ys,color=color,marker='o',markersize=4,label=f'{human:.0%} human budget',linewidth=1.2)
                for x,v in zip(xs,values):
                    axis.vlines(x,v['ci95_low']*100,v['ci95_high']*100,color=color,alpha=.6,linewidth=1.2)
                    axis.hlines([v['ci95_low']*100,v['ci95_high']*100],x-.01,x+.01,color=color,alpha=.6)
            axis.set_title(f'{title}\n'+('Hot acquisition' if boundary=='hot' else 'Load + acquisition'))
            axis.set_xticks([.25,.5,1.],['25%','50%','100%']);axis.set_xlim(.19,1.06)
            axis.set_ylim(lower-1,upper+1);axis.grid(axis='y',alpha=.16)
            if column==0:axis.set_ylabel('Recall difference (percentage points)')
            if row==1:axis.set_xlabel('Fraction of common measured-cost cap')
    primary=data[('hot',1.,'all',.1)]
    axes[0,0].scatter([1.],[primary['difference_a_minus_b']*100],s=65,facecolors='none',edgecolors='#111827',linewidths=1.2,zorder=5)
    handles,labels=axes[0,0].get_legend_handles_labels()
    fig.legend(handles,labels,loc='lower center',bbox_to_anchor=(.5,.05),ncol=3,frameon=False)
    fig.suptitle('Cached-resource audit: atomic-combined minus extra-holistic-combined recall',fontsize=13,y=.985)
    fig.text(.5,.015,'All 54 fixed cells; marginal 95% prompt-group intervals. Post-reveal exploratory; excludes fresh question generation.',ha='center',fontsize=8)
    fig.tight_layout(rect=(0,.1,1,.94));args.output_dir.mkdir(parents=True,exist_ok=True)
    fig.savefig(outputs[0],dpi=180);fig.savefig(outputs[1],metadata={'Date':None});plt.close(fig)
    receipt=dict(point_count=54,primary_point=('hot',1.,'all',.1),input_sha256=digest,
        independent_check_sha256=hashlib.sha256(validation.read_bytes()).hexdigest(),
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='all cached-cost primary-method contrasts; pointwise unadjusted intervals, not full production costs')
    with outputs[2].open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt))


if __name__=='__main__':main()
