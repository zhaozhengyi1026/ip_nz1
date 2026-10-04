"""Validated fresh-checklist runtime summary, deliberately without quality scores."""
import argparse
import hashlib
import json
import math
import statistics
from pathlib import Path
from check_fresh_t2i_vlm_scores import validate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    rubric_path = Path('research/artifacts/fresh_t2i_rubric_2026-10-04.json')
    receipt_path = args.run / 'receipt.json'
    score_path = args.run / 'scores.jsonl'
    receipt = json.loads(receipt_path.read_text(encoding='utf-8'))
    if receipt['human_labels_read'] is not False or receipt['rubric_sha256'] != hashlib.sha256(rubric_path.read_bytes()).hexdigest():
        raise ValueError('rubric/label boundary mismatch')
    rows = [json.loads(line) for line in score_path.read_text(encoding='utf-8').splitlines()]
    summary = validate(json.loads(rubric_path.read_text(encoding='utf-8')), rows)
    times = [r['inference_seconds'] for r in rows]
    summary.update(model=receipt['model'], revision=receipt['revision'], rubric_sha256=receipt['rubric_sha256'],
                   scores_sha256=hashlib.sha256(score_path.read_bytes()).hexdigest(),
                   receipt_sha256=hashlib.sha256(receipt_path.read_bytes()).hexdigest(),
                   source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   load_seconds=json.loads((args.run / 'load.json').read_text(encoding='utf-8'))['load_seconds'],
                   inference_seconds_sum=math.fsum(times), inference_seconds_mean=statistics.mean(times),
                   input_tokens=sum(r['input_tokens'] for r in rows), output_tokens=sum(r['output_tokens'] for r in rows),
                   peak_memory_bytes=max(r['peak_memory_bytes'] for r in rows),
                   timing_boundary='generate plus first-token probability and answer decode; excludes image/chat preprocessing',
                   charged_gpu_hours_estimated=False, human_quality_comparison_ready=False)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(summary, handle, indent=2)
        handle.write('\n')
    print(json.dumps(summary, indent=2))


if __name__ == '__main__': main()
