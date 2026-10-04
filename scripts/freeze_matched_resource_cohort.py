"""Full original test-pool acquisition inputs; no human labels or new questions."""
import argparse
import csv
import hashlib
import json
from pathlib import Path

from atomic_claims import validate_claims, validate_questions


def ordered(rows):
    ids=[r['sample_id'] for r in rows]
    if len(ids)!=len(set(ids)) or any(not identity for identity in ids):
        raise ValueError('duplicate/empty sample ID')
    return sorted(rows,key=lambda r:(hashlib.sha256(('6910|'+r['sample_id']).encode()).hexdigest(),r['sample_id']))


def availability(group, records, failures, normalized):
    if group in failures:return False,'frozen_question_generation_failure'
    if group not in records:raise ValueError('group absent from frozen question artifact')
    if not normalized[group]:return False,'zero_visually_verifiable_questions'
    return True,None


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    manifest=Path('research/artifacts/evalmuse_test_2600_manifest.csv')
    questions=Path('research/artifacts/qwen3vl-atomic-claim-questions-test-final.json')
    protocol=Path('research/matched_resource_followup_protocol_2026-10-04.md')
    with manifest.open(encoding='utf-8-sig',newline='') as handle:rows=list(csv.DictReader(handle))
    if len(rows)!=2600 or len({r['prompt_group'] for r in rows})!=2000:
        raise ValueError('full original pool/group counts mismatch')
    pools={pool:sum(r['experiment_pool']==pool for r in rows) for pool in ('test_seen_generators','test_heldout_generator')}
    if pools!={'test_seen_generators':2000,'test_heldout_generator':600} or any(r['split']!=r['experiment_pool'] for r in rows):
        raise ValueError('original test scope mismatch')
    artifact=json.loads(questions.read_text(encoding='utf-8'))
    if artifact['schema_version']!=9:raise ValueError('historical question schema mismatch')
    records={r['prompt_group']:r for r in artifact['records']}
    failures={r['prompt_group']:r for r in artifact['failures']}
    if len(records)!=1851 or len(failures)!=149 or set(records)&set(failures) or set(records)|set(failures)!={r['prompt_group'] for r in rows}:
        raise ValueError('historical success/failure membership mismatch')
    if len(records)!=len(artifact['records']) or len(failures)!=len(artifact['failures']):
        raise ValueError('duplicate historical groups')
    keys=('id','source_text','claim','answer','type','visually_verifiable','invalid_reason')
    normalized={}
    for group,record in records.items():
        claims=validate_claims(record['prompt'],{'claims':[{k:c[k] for k in keys} for c in record['claims']]})
        parsed=validate_questions({'questions':[{k:q[k] for k in ('claim_id','question')} for q in record['questions']]},claims)
        if parsed!=record['questions']:raise ValueError('historical normalized metadata mismatch')
        normalized[group]=parsed
    root=Path('data/evalmuse_test_2600/images')
    samples=[]
    for row in ordered(rows):
        path=Path(row['img_path'].replace('\\','/'))
        if path.is_absolute() or '..' in path.parts:raise ValueError('unsafe image path')
        group=row['prompt_group'];record=records.get(group,failures.get(group))
        if record['prompt']!=row['prompt']:raise ValueError('historical prompt mismatch')
        available,reason=availability(group,records,failures,normalized)
        item={k:row[k] for k in ('sample_id','prompt_group','prompt','generator','img_path','experiment_pool')}
        item.update(image_sha256=hashlib.sha256((root/path).read_bytes()).hexdigest(),
                    atomic_available=available,atomic_unavailable_reason=reason,
                    questions=normalized.get(group,[]),atomic_failure=failures.get(group))
        samples.append(item)
    unavailable=sum(not r['atomic_available'] for r in samples)
    if unavailable!=209:raise ValueError('historical unavailable images mismatch')
    report=dict(status='post_reveal_exploratory_matched_resource_input_freeze',human_labels_read=False,
                order_rule='ascending SHA256 UTF8(6910|sample_id), ties sample_id',samples=samples,
                images=2600,prompt_groups=2000,pools=pools,atomic_unavailable_images=unavailable,
                atomic_unavailable_reasons={reason:sum(r['atomic_unavailable_reason']==reason for r in samples)
                    for reason in ('frozen_question_generation_failure','zero_visually_verifiable_questions')},
                atomic_visual_calls=sum(len(r['questions']) for r in samples),
                fresh_question_generation_cost_measured=False,matched_resource_performance_completed=False,
                source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                input_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (manifest,questions,protocol)})
    with args.output.open('x',encoding='utf-8') as handle:json.dump(report,handle,indent=2)
    print(json.dumps({k:v for k,v in report.items() if k!='samples'}))


if __name__=='__main__':main()
