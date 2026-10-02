"""Freeze exact follow-up source bytes and pinned commands before GPU work."""
import argparse
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ('scripts/generate_atomic_claim_questions.py','scripts/generate_atomic_questions.py',
    'scripts/atomic_claims.py','scripts/run_holistic_smoke.py','scripts/run_atomic_smoke.py',
    'scripts/exploratory_prompt_templates.py','scripts/validate_image_manifest.py',
    'scripts/verify_fixed_pipeline_followup_sample.py','scripts/freeze_followup_inference_sources.py',
    'research/fixed_pipeline_followup_protocol_v1.md',
    'research/artifacts/fixed_pipeline_followup_manifest.csv',
    'research/artifacts/fixed_pipeline_followup_sample_freeze.json',
    'research/artifacts/evalmuse_replacement_400_calibration_receipt.json')


def sources(root):
    return {p:hashlib.sha256((root/p).read_bytes()).hexdigest() for p in FILES}


def commands():
    manifest = 'research/artifacts/fixed_pipeline_followup_manifest.csv'
    images = 'data/evalmuse_followup_2600/images'
    qwen = ['--model','Qwen/Qwen3-VL-8B-Instruct','--revision','0c351dd01ed87e9c1b53cbc748cba10e6187ff3b']
    gemma = ['--model','google/gemma-3-12b-it','--revision','96b6f1eccf38110c56df3a15bffe176da04bfd80']
    return dict(
        question_smoke=['python','scripts/generate_atomic_claim_questions.py','--manifest',manifest,
            '--output','{output}/smoke-questions.json','--limit','3',*qwen],
        questions=['python','scripts/generate_atomic_claim_questions.py','--manifest',manifest,
            '--output','{output}/questions.json',*qwen],
        qwen_holistic=['python','scripts/run_holistic_smoke.py','--manifest',manifest,'--image-root',images,
            '--output','{output}/qwen-holistic.json','--question-template','original',*qwen],
        gemma_holistic=['python','scripts/run_holistic_smoke.py','--manifest',manifest,'--image-root',images,
            '--output','{output}/gemma-holistic.json','--question-template','original',*gemma],
        atomic=['python','scripts/run_atomic_smoke.py','--manifest',manifest,'--image-root',images,
            '--questions','{output}/questions-final.json','--allow-question-generation-failures',
            '--output','{output}/qwen-atomic.json','--question-template','original',*qwen])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path)
    parser.add_argument('--verify',type=Path)
    args = parser.parse_args()
    if bool(args.output)==bool(args.verify):
        parser.error('choose exactly one of --output or --verify')
    if args.verify:
        receipt = json.loads(args.verify.read_text(encoding='utf-8'))
        if receipt['files']!=sources(ROOT) or receipt['commands']!=commands():
            raise ValueError('frozen sources or commands changed')
        print(json.dumps(dict(valid=True,source_files_verified=len(FILES),human_labels_read=False)))
        return
    receipt = dict(analysis_status='post_original_reveal_followup_source_preflight',human_labels_read=False,
        model_inference_started=False,files=sources(ROOT),commands=commands(),
        precision='bfloat16 as fixed by existing runners',container='nvcr.io#nvidia/pytorch:25.08-py3',
        environment='/scratch/mscbdtspod2026/zzhaodn/envs/pytorch2508',
        image_gate='All images must pass manifest/report decode+CRC+SHA validation before visual inference.',
        question_gate='Apply original one-retry policy and validate final schema9 full prompt membership before atomic scoring.',
        limitations='Source/command preflight only; batch script, installed runtime versions, image and question gates not yet verified.')
    args.output.parent.mkdir(parents=True,exist_ok=True)
    with args.output.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2)
    print(json.dumps(dict(files_frozen=len(FILES),human_labels_read=False,gpu_jobs_submitted=0)))


if __name__=='__main__':
    main()
