"""Post-result reference-relative bias diagnosis; no refitting or selection."""
import argparse
import csv
import hashlib
import json
import random
from pathlib import Path
import numpy as np
from scipy.stats import spearmanr


def main():
    parser=argparse.ArgumentParser()
    for name in ('signals','labels','output'):parser.add_argument('--'+name,type=Path,required=True)
    args=parser.parse_args()
    def read(path):
        with path.open(encoding='utf-8-sig',newline='') as handle:return list(csv.DictReader(handle))
    rows=read(args.signals);labels={r['sample_id']:r for r in read(args.labels)}
    if len(rows)!=384 or len({r['sample_id'] for r in rows})!=384:raise ValueError('fixed pilot required')
    sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
    if sha(args.signals)!='e9da0bcfdd64eb821e375ff72cbabd5d938a7f883d45cbf8df3002218e1cbc2e':raise ValueError('fixed scores changed')
    if sha(args.labels)!='0ba7d32f4877f91f86d546a063421a5abd70c5db7202bbdba4a9bb231aace701':raise ValueError('development references changed')
    scopes={}
    for name in ['all']+sorted({r['generator'] for r in rows}):
        subset=rows if name=='all' else [r for r in rows if r['generator']==name]
        q=np.array([float(r['Q']) for r in subset]);y=np.array([float(labels[r['sample_id']]['human_score_01']) for r in subset])
        bias=q-y;error=np.abs(bias)
        groups=sorted({r['prompt_group'] for r in subset})
        if len(groups)!=64:raise ValueError('fixed prompt clusters required')
        group_bias=np.array([np.mean([v for r,v in zip(subset,bias) if r['prompt_group']==g]) for g in groups])
        rng=random.Random(6910)
        draws=np.array([[rng.randrange(64) for _ in range(64)] for _ in range(2000)])
        interval=np.quantile(group_bias[draws].mean(axis=1),[.025,.975])
        scopes[name]=dict(images=len(subset),Q_mean=float(q.mean()),reference_mean=float(y.mean()),
            signed_bias=float(bias.mean()),mae=float(error.mean()),large_over_scores=int((bias>.25).sum()),
            large_under_scores=int((bias<-.25).sum()),bias_ci95=[float(v) for v in interval])
    q=np.array([float(r['Q']) for r in rows]);y=np.array([float(labels[r['sample_id']]['human_score_01']) for r in rows])
    correlations={signal:float(spearmanr([float(r[signal]) for r in rows],np.abs(q-y)).statistic) for signal in ('D','L','E')}
    available=[r for r in rows if r['atomic_available']=='True']
    correlations['L_available_only']=float(spearmanr([float(r['L']) for r in available],
        [abs(float(r['Q'])-float(labels[r['sample_id']]['human_score_01'])) for r in available]).statistic)
    report=dict(status='post_result_development_transport_diagnostic',scopes=scopes,spearman_point_estimates=correlations,
        clusters=64,replicates=2000,seed=6910,calibration_refitted=False,reserve_labels_read=False,
        bias_is_relative_to_existing_reference_not_objective_truth=True,causal_mechanism_identified=False,
        multiple_testing_adjusted=False,input_sha256=dict(signals=sha(args.signals),labels=sha(args.labels)),source_sha256=sha(Path(__file__)))
    with args.output.open('x',encoding='utf-8',newline='\n') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(dict(overall=scopes['all'],correlations=correlations)))


if __name__=='__main__':main()
