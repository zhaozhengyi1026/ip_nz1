"""Journal successful/failed original-stage attempts without editing frozen producers.

Production artifacts remain the existing producer schemas. Journals are timing
evidence, not semantic certificates. Atomic image decode is outside call timing
but included in the stage wall clock. GPU imports are deferred to execution.
"""
import argparse
import csv
import functools
import importlib
import json
import sys
import time
from pathlib import Path


class FatalGPUAttempt(BaseException):
    """Bypass producer's recoverable Exception handlers after a damaged GPU."""


class Journal:
    def __init__(self, directory, synchronize=lambda: None):
        self.directory = directory
        self.synchronize = synchronize
        self.active = {}
        self.sequence = 0
        self.write_seconds = 0.0

    def wrap(self, callback, kind):
        @functools.wraps(callback)
        def measured(*args, **kwargs):
            self.sequence += 1
            record = dict(sequence=self.sequence, kind=kind, **self.active)
            started = time.perf_counter()
            diagnostic_before = self.write_seconds
            try:
                self.synchronize()
                result = callback(*args, **kwargs)
                self.synchronize()
                record['status'] = 'success'
                if isinstance(result, dict):
                    for field in ('inference_seconds', 'input_token_count', 'generated_token_count'):
                        if field in result:
                            record[field] = result[field]
                return result
            except BaseException as error:
                record.update(status='failure', error=repr(error))
                try:
                    self.synchronize()
                except BaseException as sync_error:
                    record['synchronization_error'] = repr(sync_error)
                if isinstance(error, Exception) and any(text in repr(error).lower() for text in
                        ('out of memory', 'outofmemoryerror', 'device-side assert', 'illegal memory access')):
                    raise FatalGPUAttempt('fatal GPU attempt recorded; stop stage') from error
                raise
            finally:
                record['attempt_seconds'] = time.perf_counter() - started
                record['nested_trace_write_seconds'] = self.write_seconds - diagnostic_before
                write_started = time.perf_counter()
                with (self.directory / f'{kind}.jsonl').open('a', encoding='utf-8') as handle:
                    handle.write(json.dumps(record) + '\n')
                    handle.flush()
                self.write_seconds += time.perf_counter() - write_started
        return measured


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--stage', choices=('generation', 'holistic', 'atomic', 'extra'), required=True)
    parser.add_argument('--trace-dir', type=Path, required=True)
    args, remaining = parser.parse_known_args()
    if '--manifest' not in remaining or '--output' not in remaining:
        parser.error('producer --manifest and --output required')
    manifest = Path(remaining[remaining.index('--manifest') + 1])
    output = Path(remaining[remaining.index('--output') + 1])
    if output.exists():
        raise FileExistsError('refusing producer overwrite')
    with manifest.open(encoding='utf-8-sig', newline='') as handle:
        rows = list(csv.DictReader(handle))
    args.trace_dir.mkdir(parents=True, exist_ok=False)
    started = time.perf_counter()
    status = 'failure'
    journal = None
    try:
        import torch
        journal = Journal(args.trace_dir, torch.cuda.synchronize)
        modules = dict(generation='generate_atomic_claim_questions',
                       holistic='run_holistic_smoke', atomic='run_atomic_smoke', extra='run_holistic_smoke')
        stage = importlib.import_module(modules[args.stage])
        if args.stage == 'generation':
            prompts = {row['prompt']: row['prompt_group'] for row in rows}
            if len(prompts) != len({row['prompt_group'] for row in rows}):
                raise ValueError('prompt/group mapping ambiguous')
            original = stage.generate_one
            measured_group = journal.wrap(original, 'groups')

            def group(*values, **kwargs):
                journal.active = dict(prompt_group=prompts[values[2]])
                return measured_group(*values, **kwargs)

            stage.generate_one = group
            stage.generate_json = journal.wrap(stage.generate_json, 'calls')
        elif args.stage == 'atomic':
            indexed = {Path(row['img_path']).as_posix(): row for row in rows}
            original_path = stage.safe_image_path

            def image_path(root, relative):
                row = indexed[Path(relative).as_posix()]
                journal.active = {key: row[key] for key in ('sample_id', 'prompt_group')}
                return original_path(root, relative)

            stage.safe_image_path = image_path
            stage.score_question = journal.wrap(stage.score_question, 'calls')
        else:
            if args.stage == 'extra':
                from transformers import Qwen3_5ForConditionalGeneration

                def load_extra(model_id, revision):
                    if (model_id, revision) != ('Qwen/Qwen3.8-27B', '1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0'):
                        raise ValueError('fixed extra judge required')
                    return Qwen3_5ForConditionalGeneration.from_pretrained(
                        model_id, revision=revision, dtype=torch.bfloat16, device_map='cuda:0').eval()

                original_processor = stage.AutoProcessor

                class ProcessorAdapter:
                    @staticmethod
                    def from_pretrained(*values, **kwargs):
                        processor = original_processor.from_pretrained(*values, **kwargs)
                        original_chat = processor.apply_chat_template

                        def chat(*values, **kwargs):
                            return original_chat(*values, enable_thinking=False, **kwargs)

                        processor.apply_chat_template = chat
                        return processor

                stage.load_model = load_extra
                stage.AutoProcessor = ProcessorAdapter
                stage.ORIGINAL_QUESTION = ('Does this image accurately match the following description? '
                                           'Answer only Yes or No. Description: {prompt}')
            original = stage.score_one
            measured_score = journal.wrap(original, 'calls')

            def score(*values, **kwargs):
                row = values[2]
                journal.active = {key: row[key] for key in ('sample_id', 'prompt_group')}
                return measured_score(*values, **kwargs)

            stage.score_one = score
        sys.argv = [modules[args.stage], *remaining]
        stage.main()
        status = 'success'
    except SystemExit as error:
        status = 'partial_failure' if error.code == 2 else 'failure'
        raise
    finally:
        receipt = dict(stage=args.stage, status=status, stage_wall_seconds=time.perf_counter() - started,
                       trace_write_seconds=journal.write_seconds if journal else 0,
                       producer_output_exists=output.exists(), seed=0,
                       failed_token_counts_may_be_unavailable=True,
                       atomic_image_decode_in_stage_wall_not_call_timer=True)
        with (args.trace_dir / 'stage.json').open('x') as handle:
            json.dump(receipt, handle, indent=2)


if __name__ == '__main__':
    main()
