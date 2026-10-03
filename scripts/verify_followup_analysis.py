"""Independently recompute follow-up counts, masses and component intervals."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import random
import numpy as np


def read(path):
    with path.open(encoding='utf-8-sig',newline='') as handle:
        return list(csv.DictReader(handle))


def close(actual, expected):
    if expected is None:
        return actual in ('',None)
    return math.isclose(float(actual),float(expected),rel_tol=1e-9,abs_tol=1e-9)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('features','manifest','labels','freeze','analysis-dir','output'):
        p.add_argument('--'+name,type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): raise FileExistsError('new verification receipt required')
    features={r['sample_id']:r for r in read(a.features)}
    manifest={r['sample_id']:r for r in read(a.manifest)}
    labels={r['sample_id']:r for r in read(a.labels)}
    assert set(features)==set(labels)==set(manifest) and len(features)==2600
    freeze=json.loads(a.freeze.read_text(encoding='utf-8'))
    entries={(r['pool'],float(r['fraction']),r['method'],r['seed']):r for r in freeze['selections']}
    assert len(entries)==945
    metrics=read(a.analysis_dir/'metrics.csv')
    assert len(metrics)==8505
    pools={name:[sid for sid in features if name=='all' or manifest[sid]['experiment_pool']==name]
           for name in ('all','followup_seen','followup_heldout')}
    errors={sid:abs(float(r['audited_score'])-float(labels[sid]['human_score_01'])) for sid,r in features.items()}
    summaries={}
    for pool,ids in pools.items():
        for t in (.25,.125,.20):
            for agreement in (.10,.05,.20):
                events={sid for sid in ids if errors[sid]>t}
                region=set(); common=set()
                for sid in ids:
                    r=features[sid]; x=float(r['judge_1_score']); y=float(r['judge_2_score']); z=float(labels[sid]['human_score_01'])
                    if abs(x-y)<=agreement:
                        region.add(sid)
                        if abs(x-z)>t and abs(y-z)>t and (x-z)*(y-z)>0: common.add(sid)
                summaries[pool,t,agreement]=(events,region,common,math.fsum(errors[sid] for sid in ids))
    checked=set(); fields=0
    for r in metrics:
        seed=int(r['seed']) if r['seed'] else None
        key=(r['pool'],float(r['fraction']),r['method'],seed)
        t=float(r['error_threshold']); agreement=float(r['agreement_threshold'])
        fullkey=key+(t,agreement)
        assert fullkey not in checked; checked.add(fullkey)
        ids=pools[r['pool']]; selection=set(entries[key]['selected_ids'])
        events,region,common,total=summaries[r['pool'],t,agreement]
        selected_mass=math.fsum(errors[sid] for sid in selection)
        unselected=set(ids)-selection
        expected=dict(pool_size=len(ids),budget=len(selection),budget_fraction=len(selection)/len(ids),
            error_events=len(events),captured_error_events=len(events&selection),
            error_recall=len(events&selection)/len(events) if events else None,
            precision=len(events&selection)/len(selection),total_error_mass=total,
            captured_error_mass=selected_mass,captured_error_mass_fraction=selected_mass/total,
            unselected_mean_error=math.fsum(errors[sid] for sid in unselected)/len(unselected),
            agreement_region_size=len(region),common_error_events=len(common),captured_common_error_events=len(common&selection),
            common_error_recall=len(common&selection)/len(common) if common else None)
        for k,v in expected.items():
            assert close(r[k],v),(fullkey,k,r[k],v)
            fields+=1
    bootstrap=json.loads((a.analysis_dir/'bootstrap.json').read_text(encoding='utf-8'))
    assert len(bootstrap['comparisons'])==18
    assert bootstrap['selection_freeze_sha256']==hashlib.sha256(a.freeze.read_bytes()).hexdigest()
    assert bootstrap['label_sha256']==hashlib.sha256(a.labels.read_bytes()).hexdigest()
    draws={}; interval_fields=0; pairs=set()
    for c in bootstrap['comparisons']:
        pool=c['pool']; fraction=c['fraction']; pair=(pool,fraction,c['method_a'],c['method_b'])
        assert pair not in pairs; pairs.add(pair)
        ids=pools[pool]; names=sorted({manifest[sid]['bootstrap_component'] for sid in ids})
        assert c['cluster_count']==len(names) and c['cluster_unit']=='frozen_lexical_component'
        assert c['replicates']==2000 and c['seed']==6910
        if pool not in draws:
            rng=random.Random(6910)
            counts=np.zeros((2000,len(names)),dtype=int)
            for row in counts:
                for _ in names: row[rng.randrange(len(names))]+=1
            draws[pool]=counts
        group={name:i for i,name in enumerate(names)}
        sa=set(entries[pool,fraction,c['method_a'],None]['selected_ids'])
        sb=set(entries[pool,fraction,c['method_b'],None]['selected_ids'])
        stats=np.zeros((len(names),8))
        for sid in ids:
            e=errors[sid]; event=e>.25; x=sid in sa; y=sid in sb
            stats[group[manifest[sid]['bootstrap_component']]] += (event,e,x,y,x*event,y*event,x*e,y*e)
        sampled=draws[pool]@stats; observed=stats.sum(axis=0)
        for name,na,nb,da,db in [('error_recall',4,5,0,0),('precision',4,5,2,3),('captured_error_mass_fraction',6,7,1,1)]:
            valid=(sampled[:,da]>0)&(sampled[:,db]>0)
            delta=sampled[valid,na]/sampled[valid,da]-sampled[valid,nb]/sampled[valid,db]
            va=observed[na]/observed[da] if observed[da] else None
            vb=observed[nb]/observed[db] if observed[db] else None
            expected=dict(method_a=va,method_b=vb,difference_a_minus_b=va-vb if va is not None and vb is not None else None,
                ci95_low=float(np.quantile(delta,.025)) if len(delta) else None,
                ci95_high=float(np.quantile(delta,.975)) if len(delta) else None,
                valid_replicates=len(delta),skipped_replicates=2000-len(delta))
            for key,value in expected.items():
                assert close(c['metrics'][name][key],value),(pair,name,key)
                interval_fields+=1
    receipt=dict(valid=True,metric_rows=8505,metric_values_checked=fields,bootstrap_comparisons=18,
        bootstrap_values_checked=interval_fields,selection_freeze_sha256=bootstrap['selection_freeze_sha256'],
        inputs={str(path):hashlib.sha256(path.read_bytes()).hexdigest() for path in
                (a.features,a.manifest,a.labels,a.freeze,a.analysis_dir/'metrics.csv',a.analysis_dir/'bootstrap.json')},
        implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        scope='Independent arithmetic, membership and same-seed lexical-component bootstrap; not model reproduction or semantic certification.')
    with a.output.open('x',encoding='utf-8') as handle: json.dump(receipt,handle,indent=2)
    print(json.dumps({k:v for k,v in receipt.items() if k not in ('inputs',)}))


if __name__=='__main__': main()
