"""Run explicitly scoped public CPU checks; never infer project completion."""
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
CHECKS=('verify_fixed_pipeline_followup_sample.py','verify_frozen_failure_strata.py','check_manuscript_primary_numbers.py',
        'check_manuscript_followup_numbers.py','check_manuscript_review_entropy_numbers.py',
        'check_manuscript_structure_numbers.py','check_manuscript_exclusion_numbers.py',
        'check_manuscript_resource_numbers.py','check_manuscript_wording_numbers.py',
        'check_manuscript_backend_numbers.py','check_residual_error_reporting.py',
    'check_manuscript_citations.py','check_followup_design_counts.py','check_manuscript_matched_resource_numbers.py',
    'check_manuscript_genai_numbers.py','check_manuscript_fresh_numbers.py','check_review_delivery.py')


def run_checks(root,interpreter,env,runner=subprocess.run):
    results=[]
    for name in CHECKS:
        completed=runner([interpreter,str(root/'scripts'/name)],cwd=root,env=env,
                         capture_output=True,text=True,encoding='utf-8',errors='replace')
        results.append(dict(check=name,returncode=completed.returncode,stdout=completed.stdout,stderr=completed.stderr))
        print(json.dumps(dict(check=name,passed=completed.returncode==0)),flush=True)
        if completed.returncode:
            break
    return dict(scoped_checks_passed=len(results)==len(CHECKS) and all(r['returncode']==0 for r in results),
                results=results,private_labels_read=False,gpu_inference_replayed=False,
                all_manuscript_numbers_verified=False,project_goal_complete=False,
                limitations='Only the named public sampling/prose/citation gates; no semantic isolation, exact matched-cost or independent model-score certification.')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    target=args.output.resolve()
    if not target.is_relative_to((ROOT/'Temp').resolve()) or target.exists():
        raise ValueError('use a new receipt path under this checkout Temp')
    target.parent.mkdir(parents=True,exist_ok=True)
    env=os.environ.copy()
    temporary=target.parent/'work'
    temporary.mkdir(parents=True,exist_ok=True)
    env.update(TEMP=str(temporary),TMP=str(temporary),MPLCONFIGDIR=str(ROOT/'Temp'/'cache'/'public-check-matplotlib'))
    receipt=run_checks(ROOT,sys.executable,env)
    with target.open('x',encoding='utf-8') as handle:
        json.dump(receipt,handle,indent=2)
    print(json.dumps(dict(scoped_checks_passed=receipt['scoped_checks_passed'],receipt=str(target))))
    if not receipt['scoped_checks_passed']:
        raise SystemExit(1)


if __name__=='__main__':
    main()
