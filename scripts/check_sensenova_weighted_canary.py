"""Independent four-image provenance and full-logit probability recomputation."""
import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np

YES = [7414,9454,9693,9834]
NO = [902,2152,2308,2753]


def check(run, cohort):
    receipt = json.loads((run/'receipt.json').read_text(encoding='utf-8'))
    if receipt['model'] != 'sensenova/SenseNova-U1.5-8B-MoT' or receipt['revision'] != '9feeeab8a2792514d109cd34589342a2cc1d4ab2':
        raise ValueError('model identity mismatch')
    if receipt.get('human_labels_read') is not False or receipt.get('calibration_applied') is not False:
        raise ValueError('label-free uncalibrated scope mismatch')
    expected = cohort['samples'][:4]
    ids = [r['sample_id'] for r in expected]
    if len(ids)!=4 or receipt['sample_ids']!=ids:
        raise ValueError('fixed prefix mismatch')
    download=json.loads((run/'download.json').read_text(encoding='utf-8'))
    if download['status']!='success' or download['tensor_bytes']!=35065708928 or len(download['weight_files'])!=8:
        raise ValueError('weight acquisition receipt mismatch')
    for name,metadata in download['weight_files'].items():
        if Path(name).name!=name or not name.endswith('.safetensors') or metadata['bytes']<=0:
            raise ValueError('invalid weight shard receipt')
        if len(metadata['sha256'])!=64 or any(c not in '0123456789abcdef' for c in metadata['sha256']):
            raise ValueError('missing weight shard SHA')
    if sum(item['bytes'] for item in download['weight_files'].values())<download['tensor_bytes']:
        raise ValueError('incomplete checkpoint byte count')
    load = json.loads((run/'load.json').read_text(encoding='utf-8'))
    if load['status']!='success' or load['yes_ids']!=YES or load['no_ids']!=NO:
        raise ValueError('native loading/token gate failed')
    if any(load['loading_info'].get(key) for key in ('missing_keys','unexpected_keys','mismatched_keys','error_msgs')):
        raise ValueError('partial checkpoint loading')
    rows = [json.loads(line) for line in (run/'results.jsonl').read_text(encoding='utf-8').splitlines()]
    if [r['sample_id'] for r in rows]!=ids:
        raise ValueError('incomplete, duplicate or reordered canary')
    low_mass = non_binary = 0
    for row, sample in zip(rows,expected):
        if row['status']!='success' or row['image_sha256']!=sample['image_sha256']:
            raise ValueError('canary failure or image provenance mismatch')
        name = row['logits_file']
        if name != row['sample_id']+'.npz' or Path(name).name != name:
            raise ValueError('unsafe score artifact identity')
        with np.load(run/name,allow_pickle=False) as arrays:
            if arrays.files!=['first_token_logits']:
                raise ValueError('unexpected score payload')
            logits = arrays['first_token_logits'].astype(np.float64)
        if logits.ndim!=1 or len(logits)<=max(YES+NO) or np.isnan(logits).any() or np.isposinf(logits).any() or not np.isfinite(logits).any():
            raise ValueError('invalid full first-token logits')
        probs = np.exp(logits-np.max(logits)); probs /= probs.sum()
        yp, np_ = float(probs[YES].sum()),float(probs[NO].sum())
        for key,value in (('yes_probability',yp),('no_probability',np_),('yes_no_mass',yp+np_)):
            if not math.isclose(row[key],value,rel_tol=2e-5,abs_tol=1e-40):
                raise ValueError('full-logit probability mismatch: '+key)
        norm = yp/(yp+np_) if yp+np_>0 else None
        if norm is None:
            if row['normalized_yes'] is not None: raise ValueError('zero-mass normalization mismatch')
        elif not math.isclose(row['normalized_yes'],norm,rel_tol=2e-5,abs_tol=2e-7):
            raise ValueError('normalized probability mismatch')
        if type(row['output_tokens']) is not int or not 1<=row['output_tokens']<=8:
            raise ValueError('generation score-step count mismatch')
        if type(row['input_tokens']) is not int or row['input_tokens']<=0:
            raise ValueError('input-token count invalid')
        if len(row['grid'])!=1 or len(row['grid'][0])!=2 or any(type(n)is not int or n<=0 for n in row['grid'][0]):
            raise ValueError('native grid invalid')
        if row['image_context_tokens'] != row['grid'][0][0]*row['grid'][0][1]/4:
            raise ValueError('native image-token expansion mismatch')
        for key in ('attempt_seconds','preprocessing_seconds','inference_seconds','peak_memory_bytes'):
            if isinstance(row[key],bool) or not math.isfinite(row[key]) or row[key]<=0:
                raise ValueError('invalid measured timing/memory')
        if row['preprocessing_seconds']+row['inference_seconds']>row['attempt_seconds']+1e-6:
            raise ValueError('component time exceeds attempt')
        low_mass += yp+np_<.9
        non_binary += row['answer'].strip().lower() not in ('yes','no')
    return dict(images=4,full_logit_probability_checks=4,low_binary_mass_below_09=int(low_mass),
                non_binary_answers=int(non_binary),structural_canary_passed=True,
                expansion_format_gate_passed=not(low_mass or non_binary),
                human_labels_read=False,evaluator_accuracy_verified=False,
                attempts_seconds=sum(r['attempt_seconds'] for r in rows),
                inference_seconds=sum(r['inference_seconds'] for r in rows),
                input_tokens=sum(r['input_tokens'] for r in rows),output_tokens=sum(r['output_tokens'] for r in rows),
                input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in run.iterdir() if p.is_file()})


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    path=Path('research/artifacts/resource_control_development_cohort_2026-10-04.json')
    if hashlib.sha256(path.read_bytes()).hexdigest()!='9cdab71778e39f4b916b74f239528ba3dd0d6d258c979dce3cce7f874b728263':
        raise ValueError('frozen cohort SHA mismatch')
    report=check(args.run,json.loads(path.read_text(encoding='utf-8')))
    receipt=json.loads((args.run/'receipt.json').read_text(encoding='utf-8'))
    for key,source in [('runner_sha256','scripts/run_sensenova_weighted_canary.py'),
                       ('helper_sha256','scripts/sensenova_native_prompt.py'),
                       ('source_freeze_sha256','research/artifacts/sensenova_inference_source_2026-10-04.json')]:
        if receipt[key]!=hashlib.sha256(Path(source).read_bytes()).hexdigest():
            raise ValueError('receipt source mismatch: '+key)
    report['checker_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(report))


if __name__=='__main__':main()
