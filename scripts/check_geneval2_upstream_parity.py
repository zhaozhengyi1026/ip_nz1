"""GPU replay against isolated official functions, using a pinned shared backend.

Independent of the runner's candidate-aggregation implementation. No upstream
module import: its top-level unpinned model loading must never execute.
"""
import argparse
import hashlib
import json
from pathlib import Path

try:
    from .audit_geneval2_reproduction import selected_upstream_functions
    from .run_geneval2_scores import QwenBackend, make_tasks, publish, file_hash
except ImportError:
    from audit_geneval2_reproduction import selected_upstream_functions
    from run_geneval2_scores import QwenBackend, make_tasks, publish, file_hash


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--image-root', type=Path, required=True)
    parser.add_argument('--scoring', type=Path, required=True)
    parser.add_argument('--upstream', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    source = args.upstream.read_bytes()
    if hashlib.sha256(source).hexdigest() != '90791e35321a1a2bf65366517dd60f39037f90435490eb122c0027b52d42cda9':
        raise ValueError('upstream evaluation.py hash mismatch')
    tasks = make_tasks(json.loads(args.panel.read_text(encoding='utf-8')),
                       json.loads(args.manifest.read_text(encoding='utf-8')), args.image_root)
    scope = selected_upstream_functions(source.decode(), {'return_numeric_string', 'construct_message_with_image',
                                                         'send_message_with_image', 'vqa_score', 'tifa', 'soft_tifa'})
    backend = QwenBackend()
    scope.update(torch=backend.torch, qwen_processor=backend.processor, qwen_model=backend.model)
    comparisons = []
    for task in tasks:
        for query in task['queries']:
            path = args.scoring/(task['sample_id']+'--'+query['query_id']+'.json')
            recorded = json.loads(path.read_text(encoding='utf-8'))
            prediction, soft = scope['send_message_with_image'](query['text'], task['image_path'], answer_list=query['aliases'])
            hard = int(prediction.lower() in query['aliases'])
            comparisons.append({'sample_id': task['sample_id'], 'query_id': query['query_id'],
                                'checkpoint_sha256': file_hash(path), 'upstream_soft': soft,
                                'recorded_soft': recorded['scores']['official_soft'],
                                'absolute_difference': abs(soft-recorded['scores']['official_soft']),
                                'hard_match': hard == recorded['scores']['official_hard'],
                                'prediction_match': prediction == recorded['prediction']})
    passed = all(r['absolute_difference'] <= 1e-6 and r['hard_match'] and r['prediction_match'] for r in comparisons)
    publish(args.output, {'scope': 'query inference and candidate aggregation; not human alignment',
                          'upstream_sha256': file_hash(args.upstream), 'runtime': backend.environment,
                          'passed': passed, 'comparisons': comparisons})
    if not passed:
        raise RuntimeError('upstream parity failed; inspect saved comparisons')
    print(json.dumps({'passed': passed, 'replayed_queries': len(comparisons),
                      'max_absolute_difference': max(r['absolute_difference'] for r in comparisons)}), flush=True)


if __name__ == '__main__':
    main()
