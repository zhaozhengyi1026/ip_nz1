"""Verify complete scored question membership against a manifest and frozen source."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def verify(scoring, source, manifest, source_bytes):
    hashes = {hashlib.sha256(b).hexdigest() for b in (source_bytes, source_bytes.replace(b'\r\n', b'\n'))}
    if scoring['question_artifact_sha256'] not in hashes or scoring['failures']:
        raise ValueError('source hash mismatch or runtime failures')
    records = {r['prompt_group']: r for r in source['records']}
    failed = {r['prompt_group'] for r in source['failures']}
    if len(records) != len(source['records']) or len(failed) != len(source['failures']) or set(records) & failed:
        raise ValueError('ambiguous question group identities')
    ids = [r['sample_id'] for r in manifest]
    if len(ids) != len(set(ids)) or [r['sample_id'] for r in scoring['results']] != ids:
        raise ValueError('manifest scoring order or membership mismatch')
    groups = {r['prompt_group'] for r in manifest}
    if groups != set(records) | failed:
        raise ValueError('question group coverage mismatch')
    calls = 0
    keys = ('id', 'claim_id', 'question', 'answer', 'type')
    for expected, actual in zip(manifest, scoring['results']):
        for key in ('prompt_group', 'generator', 'img_path'):
            if actual[key].replace('\\', '/') != expected[key].replace('\\', '/'):
                raise ValueError('image identity mismatch')
        group = expected['prompt_group']
        questions = records[group]['questions'] if group in records else []
        if group in records and records[group]['prompt'] != expected['prompt']:
            raise ValueError('prompt identity mismatch')
        scored = [{k: q[k] for k in keys} for q in actual['questions']]
        frozen = [{k: q[k] for k in keys} for q in questions]
        if scored != frozen or actual['atomic_question_count'] != len(frozen) or actual['atomic_invalid_count'] != 0:
            raise ValueError('scored questions are not the complete frozen question list')
        calls += len(scored)
    return dict(valid=True, images_verified=len(ids), questions_verified=calls, human_labels_read=False)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ('artifact', 'questions', 'manifest'):
        parser.add_argument('--' + key, type=Path, required=True)
    args = parser.parse_args()
    source_bytes = args.questions.read_bytes()
    with args.manifest.open(encoding='utf-8-sig', newline='') as handle:
        manifest = list(csv.DictReader(handle))
    print(json.dumps(verify(json.loads(args.artifact.read_text(encoding='utf-8')),
                            json.loads(source_bytes), manifest, source_bytes)))


if __name__ == '__main__':
    main()
