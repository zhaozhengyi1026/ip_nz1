"""Recount literal question equality by claim ID, without labels/models/zip."""
import argparse
import hashlib
import json
from pathlib import Path


def recount(source, output):
    def unique(items,key):
        mapped={r[key]:r for r in items}
        if len(mapped)!=len(items):
            raise ValueError('duplicate '+key)
        return mapped
    old=unique(source['records'],'prompt_group')
    old_fail=unique(source['failures'],'prompt_group')
    new=unique(output['records'],'prompt_group')
    new_fail=unique(output['failures'],'prompt_group')
    if set(old)&set(old_fail) or set(new)&set(new_fail) or set(old)|set(old_fail)!=set(new)|set(new_fail):
        raise ValueError('group partition mismatch')
    if not set(new)<=set(old) or not set(old_fail)<=set(new_fail):
        raise ValueError('inherited failures became successful')
    for group,record in old_fail.items():
        if new_fail[group]!=record:
            raise ValueError('inherited failure changed')
    count=identical=0
    for group,record in new.items():
        prior=old[group]
        if record['claims']!=prior['claims'] or record['prompt']!=prior['prompt']:
            raise ValueError('frozen claims or prompt changed')
        a=unique(prior['questions'],'claim_id')
        b=unique(record['questions'],'claim_id')
        if set(a)!=set(b) or [q['claim_id'] for q in prior['questions']]!=[q['claim_id'] for q in record['questions']]:
            raise ValueError('question identity/order mismatch')
        for claim_id,q in b.items():
            if {k:v for k,v in q.items() if k!='question'}!={k:v for k,v in a[claim_id].items() if k!='question'}:
                raise ValueError('non-wording question fields changed')
            count+=1
            identical+=q['question']==a[claim_id]['question']
    return dict(valid=True,source_successful_groups=len(old),successful_groups=len(new),
                inherited_failed_groups=len(old_fail),new_failed_groups=len(new_fail)-len(old_fail),
                questions=count,identical_question_texts=identical,
                identical_percent=100*identical/count if count else None,
                human_labels_read=False,semantic_equivalence_verified=False)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--source',type=Path,required=True)
    p.add_argument('--artifact',type=Path,required=True)
    args=p.parse_args()
    source_bytes=args.source.read_bytes()
    output_bytes=args.artifact.read_bytes()
    output=json.loads(output_bytes)
    source_sha=hashlib.sha256(source_bytes).hexdigest()
    if output['source_questions_sha256']!=source_sha or output['human_labels_read'] is not False:
        raise ValueError('source hash/exposure mismatch')
    result=recount(json.loads(source_bytes),output)
    result.update(source_sha256=source_sha,artifact_sha256=hashlib.sha256(output_bytes).hexdigest(),
                  implementation_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    print(json.dumps(result))


if __name__=='__main__':
    main()
