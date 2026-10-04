"""Prepare/freeze or execute existing scorers on 24 fixed development images."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

SOURCES = ('scripts/run_genai_canary.py','scripts/run_holistic_smoke.py','scripts/run_atomic_smoke.py',
           'scripts/generate_atomic_claim_questions.py','scripts/generate_atomic_questions.py',
           'scripts/atomic_claims.py','scripts/exploratory_prompt_templates.py','scripts/validate_inference_bundle.py','superpod/genai_canary.sbatch')
QWEN = ('--model','Qwen/Qwen3-VL-8B-Instruct','--revision','0c351dd01ed87e9c1b53cbc748cba10e6187ff3b')
GEMMA = ('--model','google/gemma-3-12b-it','--revision','96b6f1eccf38110c56df3a15bffe176da04bfd80')
MANIFEST = Path('research/artifacts/genai_canary_manifest_2026-10-04.csv')
IMAGES = Path('data/genai_canary_20261004/images')
FREEZE = Path('research/artifacts/genai_canary_runtime_freeze_v3_2026-10-04.json')
REUSED_QUESTIONS = Path('artifacts/genai-canary-644184/questions.json')
ACQUISITION = Path('research/artifacts/genai_canary_image_acquisition_2026-10-04.json')


def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def commands():
    common = ['--manifest',MANIFEST.as_posix()]
    return [
        ['scripts/generate_atomic_claim_questions.py',*common,'--output','questions.json',
         '--max-claim-tokens','1536','--max-question-tokens','1536',*QWEN],
        ['scripts/run_holistic_smoke.py',*common,'--image-root',IMAGES.as_posix(),'--output','qwen-holistic.json',
         '--question-template','original','--max-new-tokens','8','--repeat-first','--batch-check-size','2',*QWEN],
        ['scripts/run_holistic_smoke.py',*common,'--image-root',IMAGES.as_posix(),'--output','gemma-holistic.json',
         '--question-template','original','--max-new-tokens','8','--repeat-first','--batch-check-size','2',*GEMMA],
        ['scripts/run_atomic_smoke.py',*common,'--image-root',IMAGES.as_posix(),'--questions','questions.json',
         '--allow-question-generation-failures','--question-template','original','--output','qwen-atomic.json',*QWEN]]


def validate_question_membership(path):
    from validate_inference_bundle import _question_groups
    with MANIFEST.open(encoding='utf-8',newline='') as handle:
        groups={r['prompt_group']:r for r in csv.DictReader(handle)}
    artifact=json.loads(path.read_text(encoding='utf-8'))
    errors=[]
    records,failures=_question_groups(artifact,groups,errors)
    if errors or artifact.get('revision')!=QWEN[-1] or artifact.get('model_id')!=QWEN[1]:
        raise ValueError('question lineage/membership invalid: '+repr(errors))
    return dict(successful_groups=len(records),failed_groups=len(failures))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare',type=Path,help='fixed development manifest; no GPU imports')
    parser.add_argument('--output',type=Path)
    parser.add_argument('--reuse-questions',type=Path,help='prepare-time local copy of fixed previous question output')
    args = parser.parse_args()
    acquisition = json.loads(ACQUISITION.read_text(encoding='utf-8'))
    if args.prepare:
        if FREEZE.exists(): raise FileExistsError('already frozen')
        plan = json.loads(Path('research/artifacts/genai_development_input_plan_2026-10-04.json').read_text(encoding='utf-8'))
        if sha(args.prepare) != plan['manifest_sha256']: raise ValueError('development source changed')
        with args.prepare.open(encoding='utf-8',newline='') as handle:
            rows = [r for r in csv.DictReader(handle) if r['canary']=='1']
        if len(rows)!=24 or {r['sample_id'] for r in rows}!={r['sample_id'] for r in acquisition['images']}:
            raise ValueError('acquisition membership mismatch')
        import io
        handle = io.StringIO(newline='')
        writer=csv.DictWriter(handle,fieldnames=list(rows[0]),lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
        expected_manifest=handle.getvalue().encode('utf-8')
        if MANIFEST.exists():
            if MANIFEST.read_bytes()!=expected_manifest: raise ValueError('existing manifest changed')
        else:
            with MANIFEST.open('xb') as output: output.write(expected_manifest)
        freeze=dict(status='development_interface_canary_not_confirmation',human_rating_values_read=False,
                    sources={p:sha(p) for p in SOURCES},manifest_sha256=sha(MANIFEST),
                    acquisition_sha256=sha(ACQUISITION),commands=commands(),
                    extra_judge_not_run_in_this_interface_canary=True,
                    full_failed_generation_cost_logging_certified=False)
        if args.reuse_questions:
            freeze['reused_questions']=dict(path=REUSED_QUESTIONS.as_posix(),sha256=sha(args.reuse_questions),
                                           previous_job=644184,**validate_question_membership(args.reuse_questions))
        with FREEZE.open('x',encoding='utf-8',newline='\n') as handle: json.dump(freeze,handle,indent=2)
        print(json.dumps({'prepared_images':len(rows),'freeze_sha256':sha(FREEZE)}))
        return
    if args.output is None: parser.error('--output required for execution')
    freeze=json.loads(FREEZE.read_text(encoding='utf-8'))
    for path,expected in freeze['sources'].items():
        if sha(path)!=expected: raise ValueError(f'changed source: {path}')
    if sha(MANIFEST)!=freeze['manifest_sha256'] or sha(ACQUISITION)!=freeze['acquisition_sha256'] or commands()!=freeze['commands']:
        raise ValueError('changed frozen input/commands')
    for row in acquisition['images']:
        path=Path(row['img_path'])
        if path.is_absolute() or '..' in path.parts or sha(IMAGES/path)!=row['sha256']:
            raise ValueError('image mismatch')
    args.output.mkdir(parents=True,exist_ok=False)
    (args.output/'runtime.json').write_text(json.dumps(dict(freeze_sha256=sha(FREEZE),
        image_hashes_checked=24,human_rating_values_read=False,python=sys.version),indent=2),encoding='utf-8')
    stages=commands()
    if 'reused_questions' in freeze:
        reused=freeze['reused_questions']
        if sha(REUSED_QUESTIONS)!=reused['sha256']: raise ValueError('reused questions changed')
        validate_question_membership(REUSED_QUESTIONS)
        with (args.output/'questions.json').open('xb') as handle: handle.write(REUSED_QUESTIONS.read_bytes())
        with (args.output/'question_reuse.json').open('x',encoding='utf-8') as handle: json.dump(reused,handle,indent=2)
        stages=stages[1:]
    for command in stages:
        actual=[]
        for value in command:
            actual.append(str(args.output/value) if value.endswith('.json') and '/' not in value else value)
        started=time.perf_counter()
        result=subprocess.run([sys.executable,*actual],check=False)
        with (args.output/'stages.jsonl').open('a',encoding='utf-8') as handle:
            handle.write(json.dumps(dict(script=command[0],wall_seconds=time.perf_counter()-started,
                                         returncode=result.returncode))+'\n')
        if result.returncode==2 and command[0]=='scripts/generate_atomic_claim_questions.py':
            validate_question_membership(args.output/'questions.json')
        elif result.returncode: raise RuntimeError('stage failed; evidence retained, no automatic restart')


if __name__=='__main__': main()
