"""Freeze a development-only semantic policy and unchanged template control."""
import argparse
import hashlib
import json
from pathlib import Path

POLICY = '''
Semantic support policy (takes precedence over any instruction to guess the closest meaning):
1. Preserve ambiguous requirements as invalid claims, not guessed valid visual claims. Use visually_verifiable=false and invalid_reason beginning AMBIGUOUS_SOURCE: followed by the competing plausible readings. Keep the exact ambiguous source substring. A bare leading or trailing number is not automatically visible lettering, an object count, or an age. Explicit count language or a request for written text resolves the relevant ambiguity; do not mark all numerical requirements invalid.
2. Historical origin, manufacture year, exact age, awards, fame, and subjective rank such as great cannot be established from still-image pixels. Retain those source requirements as invalid, with invalid_reason beginning NONVISUAL_PROVENANCE: or SUBJECTIVE_STATUS:. A date explicitly requested on a sign is visible text. Explicit vintage/retro/period appearance is a separate visually assessable style, but never invent that appearance as a substitute for a stated origin year.
3. Style such as realistic, detailed, simple, monochrome and explicit camera framing remains a visual condition under this study's existing operational convention. Do not conflate aesthetic appearance with nonvisual acclaim. A named physical object, visible attribute, complete spatial relation or physical activity remains valid unless its source meaning itself is ambiguous.
4. The exact contiguous source_text must support the complete proposition, including its target and modifiers, not just a fragment that resembles one word. Use a longer contiguous substring when needed. Split independently testable conditions; if a shared subject has two separate locations or surface types, do not bundle them in one claim. Do not drop source requirements to obtain cleaner valid outputs.
5. Keep the existing JSON schema and claim cap. Do not add fields or remove invalid claims. The question-generation stage receives only the valid claims. Do not silently reinterpret invalid requirements in repair.
'''


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    old_path=Path('research/artifacts/extraction_robustness_templates_2026-10-03.json')
    old=json.loads(old_path.read_text(encoding='utf-8'))
    control=old['variants']['source_order']
    revised=dict(control)
    for key in ('claim_system_prompt','claim_repair_system_prompt'):
        revised[key]+=POLICY
    artifact=dict(status='post_failure_development_policy_exploration',
        model=old['model'],revision=old['revision'],historical_source_sha256=old['historical_source_sha256'],
        parent_freeze_sha256=hashlib.sha256(old_path.read_bytes()).hexdigest(),
        source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        development_group_count=16,diagnostic_groups_previously_inspected=8,
        additional_groups_rule='next eight sorted development groups, not used to author policy',
        human_labels_read=False,test_labels_used_for_selection=False,
        variants={'unchanged_source_order':control,'semantic_policy_v1':revised},
        semantic_gate='retain all failures; separately review support, ambiguity, provenance and atomicity on all 16 groups; no claim of independent human semantic certification')
    with args.output.open('x',encoding='utf-8') as handle: json.dump(artifact,handle,indent=2)
    print(json.dumps(dict(variants=2,prompt_groups=16,attempts=32,
                         sha256=hashlib.sha256(args.output.read_bytes()).hexdigest())))


if __name__=='__main__':main()
