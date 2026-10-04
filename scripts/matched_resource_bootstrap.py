"""Reusable paired prompt-group bootstrap with the historical Python RNG draws."""
import random
import numpy as np


class Context:
    def __init__(self,features,labels,replicates=2000,seed=6910,threshold=.25):
        if set(features)!=set(labels) or not features or replicates<1:raise ValueError('bootstrap pool mismatch')
        self.ids=sorted(features);self.replicates=replicates;self.seed=seed;self.threshold=threshold
        names=sorted({features[k]['prompt_group'] for k in self.ids})
        lookup={name:index for index,name in enumerate(names)}
        self.group=np.array([lookup[features[k]['prompt_group']] for k in self.ids])
        self.group_count=len(names)
        q=np.array([float(features[k]['audited_score']) for k in self.ids])
        y=np.array([float(labels[k]['human_score_01']) for k in self.ids])
        if not np.isfinite(q).all() or not np.isfinite(y).all() or (q<0).any() or (q>1).any() or (y<0).any() or (y>1).any():
            raise ValueError('base/label scores outside [0,1]')
        self.errors=np.abs(q-y)
        if not np.isfinite(self.errors).all() or (self.errors>1).any():raise ValueError('invalid audited errors')
        self.events=(self.errors>threshold).astype(float)
        rng=random.Random(seed)
        self.weights=np.empty((replicates,len(names)),dtype=np.float64)
        for index in range(replicates):
            self.weights[index]=np.bincount([rng.randrange(len(names)) for _ in names],minlength=len(names))
        totals=np.stack([np.bincount(self.group,weights=self.events,minlength=len(names)),
                         np.bincount(self.group,weights=self.errors,minlength=len(names))],axis=1)
        self.sample_totals=self.weights@totals

    def selections(self,selections):
        stats=[];observed={};names=list(selections)
        for name,ids in selections.items():
            selected=set(ids)
            if not selected<=set(self.ids) or len(ids)!=len(selected):raise ValueError('selection outside pool/duplicated')
            mask=np.array([k in selected for k in self.ids],dtype=float)
            values=np.stack([np.bincount(self.group,weights=mask*self.events,minlength=self.group_count),
                             np.bincount(self.group,weights=mask,minlength=self.group_count),
                             np.bincount(self.group,weights=mask*self.errors,minlength=self.group_count)],axis=1)
            stats.append(values)
            observed[name]=dict(error_recall=float((mask*self.events).sum()/self.events.sum()) if self.events.sum() else None,
                precision=float((mask*self.events).sum()/mask.sum()) if mask.sum() else None,
                captured_error_mass_fraction=float((mask*self.errors).sum()/self.errors.sum()) if self.errors.sum() else None)
        sampled=self.weights@np.concatenate(stats,axis=1)
        outputs={}
        for index,name in enumerate(names):
            captured,count,mass=sampled[:,index*3:index*3+3].T
            with np.errstate(divide='ignore',invalid='ignore'):
                outputs[name]=dict(error_recall=captured/self.sample_totals[:,0],precision=captured/count,
                                   captured_error_mass_fraction=mass/self.sample_totals[:,1])
        return observed,outputs

    def contrast(self,observed,sampled,first,second):
        metrics={}
        for metric in ('error_recall','precision','captured_error_mass_fraction'):
            a,b=sampled[first][metric],sampled[second][metric]
            valid=np.isfinite(a)&np.isfinite(b);differences=(a-b)[valid]
            oa,ob=observed[first][metric],observed[second][metric]
            interval=np.quantile(differences,[.025,.975]) if len(differences) else [None,None]
            metrics[metric]=dict(method_a=oa,method_b=ob,difference_a_minus_b=oa-ob if oa is not None and ob is not None else None,
                ci95_low=float(interval[0]) if interval[0] is not None else None,
                ci95_high=float(interval[1]) if interval[1] is not None else None,
                valid_replicates=int(valid.sum()),skipped_replicates=int((~valid).sum()))
        return dict(cluster_unit='prompt_group',cluster_count=self.group_count,pool_size=len(self.ids),
                    error_threshold=self.threshold,replicates=self.replicates,seed=self.seed,metrics=metrics)
