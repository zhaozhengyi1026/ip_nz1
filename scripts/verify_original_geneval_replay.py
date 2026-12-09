"""CPU-only replay verification, conditional on saved detections and color logits.

Does not rerun neural networks or infer human labels.
"""
import argparse,hashlib,json,math
from pathlib import Path

COLORS=['red','orange','yellow','green','blue','purple','pink','brown','black','white']
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def relations(a,b):
    centers=[[(x[0]+x[2])/2,(x[1]+x[3])/2] for x in [a,b]]
    offset=[centers[0][j]-centers[1][j] for j in [0,1]]
    dims=[[abs(x[2]-x[0]),abs(x[3]-x[1])] for x in [a,b]]
    revised=[max(abs(offset[j])-.1*(dims[0][j]+dims[1][j]),0)*(1 if offset[j]>0 else -1 if offset[j]<0 else 0) for j in [0,1]]
    if all(abs(v)<1e-3 for v in revised):return set()
    norm=math.sqrt(sum(v*v for v in offset));dx,dy=[v/norm for v in revised]
    return {name for condition,name in [(dx<-.5,'left of'),(dx>.5,'right of'),(dy<-.5,'above'),(dy>.5,'below')] if condition}

def recompute(record,metadata):
    boxes=json.loads(record['result']['details']);traces=iter(record['color_logits']);groups=[];correct=True
    threshold=.9 if metadata['tag']=='counting' else .3
    for values in boxes.values():
        assert len(values)<=16 and all(len(b)==5 and all(math.isfinite(v) for v in b) and b[4]>threshold for b in values)
        assert all(a[4]>=b[4] for a,b in zip(values,values[1:]))
    for req in metadata.get('include',[]):
        found=boxes.get(req['class'],[])[:req['count']];matched=len(found)>=req['count']
        if matched and 'color' in req:
            logits=next(traces)
            assert len(logits)==len(found) and all(len(row)==10 and all(math.isfinite(v) for v in row) for row in logits)
            colors=[COLORS[max(range(10),key=row.__getitem__)] for row in logits]
            matched=colors.count(req['color'])>=req['count']
        if matched and 'position' in req:
            relation,target=req['position'];target_objects=groups[target]
            matched=target_objects is not None and all(relation in relations(a,b) for a in found for b in target_objects)
        correct=correct and matched;groups.append(found if matched else None)
    for req in metadata.get('exclude',[]):
        if len(boxes.get(req['class'],[]))>=req['count']:correct=False
    assert next(traces,None) is None
    return correct

def main():
    p=argparse.ArgumentParser(description=__doc__)
    for k in ['run','stage','output']:p.add_argument('--'+k,type=Path,required=True)
    p.add_argument('--baseline-12',type=Path)
    p.add_argument('--expected-images',type=int,choices=[24,72,96],default=24)
    a=p.parse_args();validation=a.run/'validation';report=json.loads((validation/'result.json').read_text())
    manifest=json.loads((a.run/'full-manifest.json').read_text());expected={r['sample_id']:r for r in manifest}
    n=a.expected_images
    assert len(manifest)==len(expected)==n and report['completed'] and report['images']==n and report['human_labels']==0
    assert report['manifest_sha256']==sha(a.run/'full-manifest.json')
    assert report['upstream_sha256']==sha(a.stage/'upstream/evaluate_images.py')=='3a21c7a7caedcf97aa9cdfcbc1c0b800c585f7adf4e34a99561025e209addc54'
    assert report['worker_sha256']==sha(a.stage/'scripts/validate_original_geneval_pretrained.py')
    assert report['thresholds']=={'threshold':.3,'counting_threshold':.9,'max_objects':16,'max_overlap':1.,'position_threshold':.1}
    assert report['weights']=={'detector_sha256':'743b7d99015f1224c6d57fd4b14d04b15cc8ec72ae7ee7831e7c71d8873b7a54','clip_sha256':'b8cca3fd41ae0c99ba7e8951adf17d267cdb84cd88be6f7c2e0eca1737a03836'}
    assert {r['source'] for r in manifest}=={'sdv2_historical','if_xl_historical','sdxl','qwen_image'}
    for source in {r['source'] for r in manifest}:assert sum(r['source']==source for r in manifest)==n//4
    passes={};checked=0
    for name in ['legacy_primary','legacy_repeat','modern_sensitivity']:
        rows=json.loads((validation/(name+'.json')).read_text());assert len(rows)==n and {r['sample_id'] for r in rows}==set(expected)
        for r in rows:
            item=expected[r['sample_id']];assert sha(item['image_path'])==item['image_sha256']==r['image_sha256']
            assert r['result']['filename']==item['image_path'] and json.loads(r['result']['metadata'])==item['metadata']
            assert r['result']['prompt']==item['metadata']['prompt'] and r['result']['tag']==item['metadata']['tag']
            assert type(r['result']['correct']) is bool and recompute(r,item['metadata'])==r['result']['correct']
            checked+=1
        passes[name]={r['sample_id']:r for r in rows}
    assert passes['legacy_primary']==passes['legacy_repeat']==passes['modern_sensitivity']
    baseline=None
    if a.baseline_12:
        old=json.loads(a.baseline_12.read_text());assert len(old)==12
        baseline={'images':12,'correct_equal':all(r['result']['correct']==passes['legacy_primary'][r['sample_id']]['result']['correct'] for r in old),
                  'records_equal':all(r==passes['legacy_primary'][r['sample_id']] for r in old)}
        assert baseline['correct_equal']
    receipt={'scope':'conditional_rule_recomputation_on_saved_detections_not_neural_or_human_validation','passed':True,
       'images':n,'record_rule_checks':checked,'three_passes_exact':True,'historical_cross_job_check':baseline,'human_reference_available':False,
       'input_hashes':{n:sha(validation/(n+'.json')) for n in ['legacy_primary','legacy_repeat','modern_sensitivity','result']}}
    with a.output.open('x',encoding='utf-8') as f:json.dump(receipt,f,indent=2)
    print(json.dumps(receipt))

if __name__=='__main__':main()
