"""Freeze full-extraction prompt variants without importing GPU dependencies."""
import argparse
import ast
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    path = Path('scripts/generate_atomic_claim_questions.py')
    tree = ast.parse(path.read_text(encoding='utf-8'))
    names = ('CLAIM_SYSTEM_PROMPT', 'CLAIM_REPAIR_SYSTEM_PROMPT', 'QUESTION_SYSTEM_PROMPT')
    originals = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in names:
                    originals[target.id] = ast.literal_eval(node.value)
    if set(originals) != set(names): raise ValueError('template source missing')
    approaches = {
        'source_order': '\nOrganization instruction: inspect the source from left to right. Enumerate each independently testable condition in source order before finalizing the same required JSON schema. Do not output your intermediate reasoning.',
        'category_pass': '\nOrganization instruction: check objects, counts, attributes, relations, activities, text, styles and nonvisual requirements in separate passes. Deduplicate only identical propositions, not different conditions sharing a source span. Output only the required JSON schema, no intermediate reasoning.'}
    variants = {}
    for name, extra in approaches.items():
        variants[name] = {'claim_system_prompt': originals['CLAIM_SYSTEM_PROMPT']+extra,
                          'claim_repair_system_prompt': originals['CLAIM_REPAIR_SYSTEM_PROMPT']+extra,
                          'question_system_prompt': originals['QUESTION_SYSTEM_PROMPT']}
    receipt = {'status':'post_reveal_exploratory_development_canary',
               'historical_source_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
               'model':'Qwen/Qwen3.8-27B', 'revision':'1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0',
               'human_labels_read':False, 'original_sources_modified':False,
               'variants':variants, 'gate':'schema/coverage then manual semantic checks; no test-score variant selection'}
    with args.output.open('x',encoding='utf-8') as handle: json.dump(receipt,handle,indent=2)
    print(json.dumps({'variants':len(variants),'freeze_sha256':hashlib.sha256(args.output.read_bytes()).hexdigest()}))


if __name__ == '__main__': main()
