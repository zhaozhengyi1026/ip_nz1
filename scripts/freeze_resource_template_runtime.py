"""Freeze the exact files used by resource/template production before scoring."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

FILES = (
    'scripts/freeze_resource_template_runtime.py',
    'scripts/exploratory_prompt_templates.py',
    'scripts/run_holistic_smoke.py', 'scripts/run_atomic_smoke.py',
    'research/exploratory_resource_template_protocol_v1.md',
    'superpod/resource_template_production.sbatch',
    'research/artifacts/evalmuse_replacement_development_400_manifest.csv',
    'research/artifacts/evalmuse_test_2600_manifest.csv',
    'research/artifacts/qwen3vl-atomic-claim-questions-replacement-final.json',
    'research/artifacts/qwen3vl-atomic-claim-questions-test-final.json',
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    receipt = {'analysis_status': 'exploratory_post_reveal_resource_template',
               'created_utc': datetime.now(timezone.utc).isoformat(), 'human_labels_read': False,
               'files': {name: hashlib.sha256((root / name).read_bytes()).hexdigest() for name in FILES},
               'model_revisions': {'Qwen/Qwen3-VL-8B-Instruct': '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',
                                   'google/gemma-3-12b-it': '96b6f1eccf38110c56df3a15bffe176da04bfd80'}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps({'files_frozen': len(FILES), 'human_labels_read': False}))


if __name__ == '__main__':
    main()
