"""Run one frozen base generation plus at most one original-policy retry."""
import argparse
import hashlib
import json
import platform
from pathlib import Path
import subprocess
import sys
try:
    from .freeze_followup_inference_sources import sources, commands, ROOT
except ImportError:
    from freeze_followup_inference_sources import sources, commands, ROOT


def checked(command, accepted=(0,)):
    result = subprocess.run(command)
    if result.returncode not in accepted:
        raise RuntimeError(f'command failed with exit {result.returncode}: {command}')
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-freeze',type=Path,required=True)
    parser.add_argument('--output-dir',type=Path,required=True)
    args = parser.parse_args()
    freeze = json.loads(args.source_freeze.read_text(encoding='utf-8'))
    if freeze['files']!=sources(ROOT) or freeze['commands']!=commands():
        raise ValueError('frozen sources/commands changed')
    if args.output_dir.exists():
        raise FileExistsError('use a fresh job-specific output directory')
    import torch, transformers
    args.output_dir.mkdir(parents=True)
    out = args.output_dir
    manifest = ROOT / 'research/artifacts/fixed_pipeline_followup_manifest.csv'
    base_command = [v.replace('{output}',str(out)) for v in freeze['commands']['questions']]
    base_command[0]=sys.executable
    extra_sources = ('scripts/run_followup_question_production.py','scripts/prepare_atomic_claim_retry.py',
                     'scripts/merge_atomic_claim_retries.py','scripts/validate_atomic_question_job_output.py',
                     'superpod/followup_question_production.sbatch')
    runtime = dict(python=platform.python_version(),torch=torch.__version__,transformers=transformers.__version__,
        cuda=torch.version.cuda,gpu=torch.cuda.get_device_name(0),base_command=base_command,
        source_freeze_sha256=hashlib.sha256(args.source_freeze.read_bytes()).hexdigest(),
        additional_sources={p:hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in extra_sources},
        human_labels_read=False,image_inputs_read=False,retry_policy='at most one retry for all initial structural failures; no template change')
    with (out/'runtime.json').open('x',encoding='utf-8') as handle:
        json.dump(runtime,handle,indent=2)
    status=checked(base_command,(0,2))
    checked([sys.executable,'scripts/prepare_atomic_claim_retry.py','--manifest',str(manifest),
        '--artifact',str(out/'questions.json'),'--retry-manifest',str(out/'retry-manifest.csv'),
        '--report',str(out/'base-validation.json')])
    base=json.loads((out/'questions.json').read_text(encoding='utf-8'))
    if (status==2)!=bool(base['failures']):
        raise ValueError('base exit/failure records mismatch')
    merge=[sys.executable,'scripts/merge_atomic_claim_retries.py','--base',str(out/'questions.json')]
    if base['failures']:
        retry_command=base_command.copy()
        retry_command[retry_command.index('--manifest')+1]=str(out/'retry-manifest.csv')
        retry_command[retry_command.index('--output')+1]=str(out/'retry-questions.json')
        retry_status=checked(retry_command,(0,2))
        checked([sys.executable,'scripts/validate_atomic_question_job_output.py','--manifest',str(out/'retry-manifest.csv'),
            '--artifact',str(out/'retry-questions.json')])
        retry=json.loads((out/'retry-questions.json').read_text(encoding='utf-8'))
        if (retry_status==2)!=bool(retry['failures']):
            raise ValueError('retry exit/failure records mismatch')
        merge+=['--retry',str(out/'retry-questions.json')]
    merge+=['--output',str(out/'questions-final.json')]
    checked(merge)
    checked([sys.executable,'scripts/prepare_atomic_claim_retry.py','--manifest',str(manifest),
        '--artifact',str(out/'questions-final.json'),'--retry-manifest',str(out/'remaining-failures-not-for-retry.csv'),
        '--report',str(out/'final-validation.json')])
    print('Finished one base pass and at most one retry; final failures remain unavailable.',flush=True)


if __name__=='__main__':
    main()
