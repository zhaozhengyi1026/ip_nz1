"""Post-human-result exploratory paired prompt bootstrap of fixed mismatches."""
import argparse
import hashlib
import json
import random
from pathlib import Path
import numpy as np


def analyze(summary, replicates=2000, seed=6910):
    names=('Qwen/Qwen3.8-27B','google/gemma-4-26B-A4B-it')
    if not summary['complete_export'] or set(summary['judges'])!=set(names):
        raise ValueError('complete human export and both frozen judges required')
    prompts=sorted(summary['prompts'])
    if len(prompts)!=12:raise ValueError('twelve paired prompts required')
    rng=random.Random(seed)
    draws=np.array([[rng.randrange(12) for _ in range(12)] for _ in range(replicates)])
    results={}
    for channel in ('all','flux2','ming'):
        values=[]
        for name in names:
            sequence=[]
            for prompt in prompts:
                groups=summary['judges'][name]['prompts'][prompt]
                selected=[groups[c] for c in ('flux2','ming')] if channel=='all' else [groups[channel]]
                if any(g['images_with_certain_comparisons']!=2 for g in selected):
                    raise ValueError('missing image comparison cannot silently change paired denominator')
                sequence.append(sum(g['image_equal_weight_certain_mismatch_fraction'] for g in selected)/len(selected))
            values.append(np.array(sequence))
        difference=values[0]-values[1]
        interval=np.quantile(difference[draws].mean(axis=1),[.025,.975])
        results[channel]=dict(qwen_prompt_equal_mismatch=float(values[0].mean()),gemma_prompt_equal_mismatch=float(values[1].mean()),
                              difference_qwen_minus_gemma=float(difference.mean()),ci95_low=float(interval[0]),ci95_high=float(interval[1]),
                              prompts_with_difference=int(np.count_nonzero(difference)),clusters=12)
    return dict(status='post_result_single_reviewer_exploratory',replicates=replicates,seed=seed,
                uncertain_answers_excluded_from_certain_comparison_not_imputed=True,
                fixed_predictions_not_reselected=True,multiple_testing_adjusted=False,
                population_model_ranking_claimed=False,results=results)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--summary',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    report=analyze(json.loads(args.summary.read_text(encoding='utf-8')))
    report['input_sha256']=hashlib.sha256(args.summary.read_bytes()).hexdigest()
    report['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(report))


if __name__=='__main__':main()
