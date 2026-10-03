"""Check selected follow-up design prose against frozen sample metadata.

This checks saved-receipt/prose consistency, not semantic isolation or raw
sampling reconstruction (which has a separate verifier).
"""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check(receipt, text):
    expected = (
        f"{receipt['eligible_image_rows']:,} eligible images in {receipt['eligible_groups']} prompt groups",
        f"and {receipt['eligible_components']} lexical components",
        f"{receipt['selected_seen']:,} seen-generator and all {receipt['selected_heldout']} eligible Dreamina",
    )
    if receipt['selected_total'] != receipt['selected_seen'] + receipt['selected_heldout']:
        raise ValueError('inconsistent selected total')
    if receipt['reserved_seen_pairs'] != receipt['selected_heldout']:
        raise ValueError('reserved seen-pair count differs from heldout count')
    for snippet in expected:
        if snippet not in text:
            raise ValueError(f'missing design snippet: {snippet}')
    return len(expected)


if __name__ == '__main__':
    receipt = json.loads((ROOT/'research/artifacts/fixed_pipeline_followup_sample_freeze.json').read_text(encoding='utf-8'))
    text = (ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
    section = text.split('## 5. Results')[0].split('On all 2,991 unique source prompt texts,')[1]
    print(json.dumps({'checked_prose_snippets': check(receipt, section), 'raw_sampling_recomputed': False}))
