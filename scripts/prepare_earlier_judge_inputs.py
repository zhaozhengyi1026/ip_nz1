"""Bind the existing 128 images and questions; no label- or score-driven selection."""
import argparse,json,hashlib,shutil
from pathlib import Path
try:
    from .run_geneval2_scores import make_tasks,digest
except ImportError:
    from run_geneval2_scores import make_tasks,digest

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--stage',type=Path,required=True);a=p.parse_args();stage=a.stage
    inputs=stage/'inputs';inputs.mkdir(exist_ok=False)
    panel=Path('Temp/runs/20261019/geneval2-reproduction-audit-1650/pilot_panel.json')
    assert sha(panel)=='af8dec0dd82b84d56b98ddf02dc8f76aadedc48e43eeded45c6fe21d638dfe08'
    shutil.copyfile(panel,inputs/'panel.json');rows=[];old={}
    root=Path('Temp/runs/20261019/geneval2-pilot-692364')
    for key in ['sdxl','qwen_image']:
        gen=root/('generation-'+key)
        for r in json.loads((gen/'manifest-64.json').read_text(encoding='utf-8')):
            rows.append({**r,'image_path':(gen/'samples'/r['image_path']).as_posix()})
        cfg=json.loads((root/('scoring-'+key)/'run.json').read_text(encoding='utf-8'))
        assert digest(cfg['config'])==cfg['fingerprint']
        for r in cfg['config']['tasks']:assert r['sample_id'] not in old;old[r['sample_id']]=r
    panel_rows=json.loads(panel.read_text(encoding='utf-8'));tasks=make_tasks(panel_rows,rows,Path('.'))
    assert len(tasks)==128 and sum(len(t['queries']) for t in tasks)==1068
    assert {t['sample_id']:{k:v for k,v in t.items() if k!='image_path'} for t in tasks}==old
    # Deterministic technical coverage only, decided from prompt IDs, never review labels.
    ids=sorted({r['prompt_id'] for r in panel_rows});selected={ids[0],ids[-1]}
    canary=[r for r in rows if r['prompt_id'] in selected];assert len(canary)==4
    for name,value in [('manifest-128.json',rows),('manifest-canary.json',canary)]:
        with (inputs/name).open('x',encoding='utf-8') as f:json.dump(value,f,indent=2)
    out={'passed':True,'images':128,'prompt_clusters':64,'queries':1068,'canary_images':4,
         'canary_queries':sum(len(t['queries']) for t in tasks if t['prompt_id'] in selected),
         'selection':'lexically_first_and_last_frozen_prompt_ids_both_generators',
         'same_tasks_questions_aliases_skills_image_hashes_as_prior':True,'human_labels_uploaded':0,
         'panel_sha256':sha(panel),'manifest_sha256':sha(inputs/'manifest-128.json'),
         'all_prior_tasks_sha256':digest(old),'no_new_generation_or_human_labels':True}
    with (stage/'input-verification.json').open('x',encoding='utf-8') as f:json.dump(out,f,indent=2)
    print(json.dumps(out))
if __name__=='__main__':main()
