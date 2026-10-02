"""Inventory measured development/test runtimes without estimating missing tokens."""
import csv
import hashlib
import json
from pathlib import Path
try:
    from .atomic_availability import unavailable_reasons
except ImportError:
    from atomic_availability import unavailable_reasons

ROOT = Path(__file__).resolve().parents[1]


def summarize(artifact):
    rows = artifact['results']
    atomic = all('questions' in r for r in rows)
    calls = [q for r in rows for q in r['questions']] if atomic else rows
    generated_known = all('generated_token_ids' in c for c in calls)
    return dict(images=len(rows), visual_calls=len(calls),
                inference_seconds=sum(c['inference_seconds'] for c in calls),
                input_tokens=sum(c['input_token_count'] for c in calls),
                generated_tokens=sum(len(c['generated_token_ids']) for c in calls) if generated_known else '',
                generated_token_status='measured' if generated_known else 'not recorded; no estimate',
                model_load_seconds=artifact['load_seconds'],
                peak_inference_memory_bytes=artifact['inference_peak_memory_bytes'],
                peak_load_memory_bytes=artifact.get('load_peak_memory_bytes', ''),
                runtime_failures=len(artifact['failures']),
                unavailable_images=sum(bool(unavailable_reasons(r)) for r in rows) if atomic else 0)


def main():
    records = []
    for job, templates in ((627809, ('alternative',)), (628291, ('verification',))):
        base = ROOT / f'Temp/{"exploratory" if job == 627809 else "resource-template"}-production-{job}'
        for pool in ('development', 'test'):
            for family in ('qwen', 'gemma'):
                template = templates[0]
                path = base / pool / f'{family}-{template}-holistic.json'
                artifact = json.loads(path.read_text(encoding='utf-8'))
                records.append(dict(job=job, pool=pool, route=f'{family}_{template}_holistic',
                                    source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(), **summarize(artifact)))
    for pool in ('development', 'test'):
        path = ROOT / f'Temp/resource-template-production-628291/{pool}/qwen-verification-atomic.json'
        records.append(dict(job=628291, pool=pool, route='qwen_verification_atomic',
                            source_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
                            **summarize(json.loads(path.read_text(encoding='utf-8')))))
    output = ROOT / 'research/artifacts/exploratory_resource_runtime_inventory.csv'
    with output.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(records[0]))
        writer.writeheader()
        writer.writerows(records)
    print(json.dumps(dict(rows=len(records), human_labels_read=False,
                          atomic_generated_tokens='unrecorded; do not derive from decoded text')))


if __name__ == '__main__':
    main()
