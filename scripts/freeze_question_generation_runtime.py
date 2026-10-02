"""Record exact full question-generation production sources before inference."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

FILES = ('scripts/freeze_question_generation_runtime.py',
         'scripts/regenerate_atomic_questions.py', 'scripts/atomic_claims.py',
         'scripts/generate_atomic_questions.py', 'scripts/run_atomic_smoke.py',
         'scripts/validate_reworded_questions.py',
         'research/exploratory_question_generation_protocol_v1.md',
         'superpod/question_generation_production.sbatch',
         'research/artifacts/evalmuse_replacement_development_400_manifest.csv',
         'research/artifacts/evalmuse_test_2600_manifest.csv',
         'research/artifacts/qwen3vl-atomic-claim-questions-replacement-final.json',
         'research/artifacts/qwen3vl-atomic-claim-questions-test-final.json')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    receipt = dict(analysis_status='exploratory_post_reveal_question_generation',
                   created_utc=datetime.now(timezone.utc).isoformat(), human_labels_read=False,
                   files={p: hashlib.sha256((root/p).read_bytes()).hexdigest() for p in FILES},
                   model_id='Qwen/Qwen3-VL-8B-Instruct', revision='0c351dd01ed87e9c1b53cbc748cba10e6187ff3b')
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(dict(files_frozen=len(FILES), human_labels_read=False)))


if __name__ == '__main__':
    main()
