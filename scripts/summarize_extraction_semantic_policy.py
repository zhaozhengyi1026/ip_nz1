"""Complete-grid structural comparison; never substitute counts for semantics."""
import argparse
import hashlib
import json
import math
from pathlib import Path
from check_extraction_robustness_canary import validate


def summarize(receipt,rows,generations,freeze):
    checked=validate(receipt,rows,generations,freeze)
    groups=receipt['prompt_groups']
    diagnostic_count=freeze.get('diagnostic_groups_previously_inspected',len(groups))
    if not 0<=diagnostic_count<=len(groups): raise ValueError('invalid diagnostic split')
    subsets={'previously_inspected':groups[:diagnostic_count],
             'additional_development':groups[diagnostic_count:]}
    summaries=[]
    for variant in freeze['variants']:
        for subset,selected in subsets.items():
            selected=set(selected)
            attempts=[r for r in rows if r['variant']==variant and r['prompt_group'] in selected]
            traces=[g for g in generations if g['variant']==variant and g['prompt_group'] in selected]
            successes=[r for r in attempts if r['success']]
            claims=[c for r in successes for c in r['result']['claims']]
            invalid=[c for c in claims if not c['visually_verifiable']]
            reasons={}
            for claim in invalid:
                reason=claim['invalid_reason'].split(':',1)[0]
                prefix=reason if reason in ('AMBIGUOUS_SOURCE','NONVISUAL_PROVENANCE','SUBJECTIVE_STATUS') else 'other_unclassified'
                reasons[prefix]=reasons.get(prefix,0)+1
            summaries.append(dict(variant=variant,subset=subset,attempts=len(attempts),
                successes=len(successes),failures=len(attempts)-len(successes),
                claims_on_successes=len(claims),valid_claims_on_successes=len(claims)-len(invalid),
                invalid_claims_on_successes=len(invalid),invalid_reason_prefixes=reasons,
                successful_groups_with_zero_valid_claims=[r['prompt_group'] for r in successes
                    if not any(c['visually_verifiable'] for c in r['result']['claims'])],
                question_count_on_successes=sum(len(r['result']['questions']) for r in successes),
                generation_count_including_failures=len(traces),
                input_tokens_including_failures=sum(g['input_token_count'] for g in traces),
                output_tokens_including_failures=sum(g['generated_token_count'] for g in traces),
                generation_seconds_including_failures=math.fsum(g['inference_seconds'] for g in traces),
                attempt_seconds_including_failures=math.fsum(r['attempt_seconds'] for r in attempts)))
    paired=[]
    names=list(freeze['variants'])
    if len(names)!=2:raise ValueError('paired comparison requires exactly two frozen variants')
    lookup={(r['variant'],r['prompt_group']):r for r in rows}
    for group in groups:
        left,right=(lookup[(name,group)] for name in names)
        item=dict(prompt_group=group,subset='previously_inspected' if group in groups[:diagnostic_count] else 'additional_development',
                  left_success=left['success'],right_success=right['success'])
        if left['success'] and right['success']:
            def propositions(row):
                return {(c['claim'].strip(),c['answer'],c['type'],c['visually_verifiable']) for c in row['result']['claims']}
            a,b=propositions(left),propositions(right)
            item.update(exact_proposition_overlap=len(a&b),left_only_exact_propositions=len(a-b),
                        right_only_exact_propositions=len(b-a))
        paired.append(item)
    return dict(structural_validation=checked,variants=names,summaries=summaries,
                paired_exact_text_differences=paired,semantic_review_complete=False,
                lower_invalid_count_means_better=False,greater_invalid_count_means_better=False,
                lexical_difference_is_semantic_error=False,human_labels_read=False,
                failure_counts_excluded_from_denominator=False)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--freeze',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    def read(name):return json.loads((args.run/name).read_text(encoding='utf-8'))
    def lines(name):return [json.loads(line) for line in (args.run/name).read_text(encoding='utf-8').splitlines()]
    if read('receipt.json')['template_freeze_sha256']!=hashlib.sha256(args.freeze.read_bytes()).hexdigest():
        raise ValueError('template receipt provenance mismatch')
    report=summarize(read('receipt.json'),lines('results.jsonl'),lines('generations.jsonl'),
                     json.loads(args.freeze.read_text(encoding='utf-8')))
    report['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    report['input_sha256']={name:hashlib.sha256((args.run/name).read_bytes()).hexdigest()
                          for name in ('receipt.json','results.jsonl','generations.jsonl')}
    report['freeze_sha256']=hashlib.sha256(args.freeze.read_bytes()).hexdigest()
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps(dict(completed_attempts=report['structural_validation']['completed_attempts'],
                         semantic_review_complete=False)))


if __name__=='__main__':main()
