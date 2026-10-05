"""Validate and summarize same-input costs; no label reads or superiority claim."""
import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path

from run_genai_cost_pilot import FREEZE, MANIFEST, QWEN, commands, sha, validate_output
from validate_inference_bundle import _question_groups, _validate_atomic, _identity_errors, _finite_probability


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def journal(path):
    return [json.loads(line) for line in path.read_text(encoding='utf-8').splitlines()]


def check_times(records):
    for row in records:
        attempt, nested = row['attempt_seconds'], row['nested_trace_write_seconds']
        if (row['status'] not in ('success', 'failure') or not math.isfinite(attempt)
                or not math.isfinite(nested) or not 0 <= nested <= attempt):
            raise ValueError('invalid attempt timing/status')


def summarize(run):
    runtime = load(run / 'runtime.json')
    if runtime['freeze_sha256'] != sha(FREEZE):
        raise ValueError('runtime freeze mismatch')
    smoke = runtime['smoke']
    plan = commands(smoke)
    manifest = Path(plan[0][plan[0].index('--manifest') + 1])
    with manifest.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != (24 if smoke else 384) or runtime['image_hashes_checked'] != len(rows):
        raise ValueError('unexpected fixed runtime scope')
    stages = journal(run / 'stages.jsonl')
    if len(stages) != 5 or not (run / 'complete.json').exists():
        raise ValueError('all five completed stages required')
    question_path = run / 'questions.json'
    questions = load(question_path)
    errors = []
    records, failures = _question_groups(questions, {r['prompt_group']: r for r in rows}, errors)
    phases = []
    artifacts = []
    for index, command in enumerate(plan):
        stage = command[command.index('--stage') + 1]
        output_path = run / command[command.index('--output') + 1]
        artifact = validate_output(output_path, command, rows)
        artifacts.append(artifact)
        trace = run / f'trace-{index}'
        calls = journal(trace / 'calls.jsonl')
        groups = journal(trace / 'groups.jsonl') if stage == 'generation' else []
        check_times(calls + groups)
        sequences = [r['sequence'] for r in calls + groups]
        if sorted(sequences) != list(range(1, len(sequences) + 1)):
            raise ValueError('missing/duplicate journal sequence')
        if stages[index]['stage'] != stage or stages[index]['returncode'] not in (0, 2):
            raise ValueError('unexpected stage exit/order')
        inner = load(trace / 'stage.json')
        if inner['stage'] != stage or inner['status'] not in ('success', 'partial_failure'):
            raise ValueError('invalid stage journal')
        if stage == 'generation':
            group_status = {r['prompt_group']: r['status'] for r in groups}
            expected = {**{g: 'success' for g in records}, **{g: 'failure' for g in failures}}
            if group_status != expected or len(groups) != len(expected):
                raise ValueError('generation group journal differs from producer')
            if {r['prompt_group'] for r in calls} != set(expected):
                raise ValueError('unmeasured generation group')
            for group in groups:
                measured = math.fsum(r['attempt_seconds'] for r in calls if r['prompt_group'] == group['prompt_group'])
                if measured > group['attempt_seconds'] + 1e-5:
                    raise ValueError('calls exceed enclosing group time')
            masses = []
        elif stage == 'atomic':
            _validate_atomic(artifact, rows, records, failures, QWEN[1], question_path,
                             QWEN[0], sha(question_path), sha(manifest), errors)
            masses = [q['yes_no_total_probability_mass'] for r in artifact['results'] for q in r['questions']]
        else:
            expected_template = ('Does this image accurately match the following description? Answer only Yes or No. Description: {prompt}'
                                 if stage == 'extra' else 'Does this image faithfully satisfy the factual content and requested attributes in the prompt below? Ignore purely aesthetic preference unless the prompt explicitly requests a style. Answer Yes or No. Prompt: {prompt}')
            if artifact['question_template'] != expected_template or artifact['question_template_sha256'] != hashlib.sha256(expected_template.encode()).hexdigest():
                raise ValueError('holistic template mismatch')
            indexed = {r['sample_id']: r for r in rows}
            for result in artifact['results']:
                _identity_errors(result, indexed[result['sample_id']], stage, errors)
                for field in ('normalized_yes_probability', 'yes_no_total_probability_mass'):
                    if not _finite_probability(result[field]):
                        errors.append(stage + ': invalid binary probability')
            masses = [r['yes_no_total_probability_mass'] for r in artifact['results']]
        if stage != 'generation':
            expected_success = Counter()
            for result in artifact['results']:
                expected_success[result['sample_id']] += len(result['questions']) if stage == 'atomic' else 1
            expected_failure = Counter(r['sample_id'] for r in artifact['failures'])
            for status, expected in (('success', expected_success), ('failure', expected_failure)):
                actual = Counter(r['sample_id'] for r in calls if r['status'] == status)
                # Counter ignores zero-count entries for unavailable atomic rows.
                if actual != expected:
                    raise ValueError('visual journal count/status mismatch: ' + stage)
        call_seconds = math.fsum(r['attempt_seconds'] for r in calls)
        group_seconds = math.fsum(r['attempt_seconds'] - r['nested_trace_write_seconds'] for r in groups)
        if stages[index]['wall_seconds'] + 1e-5 < inner['stage_wall_seconds']:
            raise ValueError('child stage exceeds parent process time')
        if inner['stage_wall_seconds'] < call_seconds:
            raise ValueError('calls exceed stage wall')
        phases.append(dict(stage=stage, calls=len(calls), failed_calls=sum(r['status'] == 'failure' for r in calls),
                           process_wall_seconds=stages[index]['wall_seconds'],
                           load_seconds=artifact['load_seconds'], call_attempt_seconds=call_seconds,
                           group_attempt_seconds_excluding_nested_trace=group_seconds if groups else None,
                           failed_group_attempt_seconds=math.fsum(r['attempt_seconds'] - r['nested_trace_write_seconds']
                                                                  for r in groups if r['status'] == 'failure') if groups else None,
                           trace_write_seconds=inner['trace_write_seconds'],
                           minimum_binary_mass=min(masses) if masses else None))
    if errors:
        raise ValueError('measurement validation failed: ' + repr(errors))
    shared = phases[1]['process_wall_seconds'] + phases[2]['process_wall_seconds']
    atomic = phases[0]['process_wall_seconds'] + phases[3]['process_wall_seconds']
    extra = phases[4]['process_wall_seconds']
    return dict(status='same_input_development_cost_measurements_validated', smoke=smoke,
                images=len(rows), prompt_groups=len(records) + len(failures),
                successful_question_groups=len(records), failed_question_groups=len(failures),
                atomic_available_rows=sum(r['atomic_mean_raw'] is not None for r in artifacts[3]['results']),
                phases=phases, shared_baseline_process_seconds=shared,
                fresh_atomic_increment_process_seconds=atomic, extra_increment_process_seconds=extra,
                atomic_to_extra_increment_process_ratio=atomic / extra,
                shared_plus_atomic_process_seconds=shared + atomic,
                shared_plus_extra_process_seconds=shared + extra,
                total_actual_five_process_seconds=math.fsum(p['process_wall_seconds'] for p in phases),
                process_boundaries_include_actual_loads_not_idealized_resident_model=True,
                failed_question_generation_not_free=True, repeat_batch_not_requested_in_timed_run=True,
                raw_logits_independently_recomputed=False, semantic_quality_certified=False,
                human_rating_values_read=False, full_cost_superiority_claimed=False,
                input_sha256={str(p.relative_to(run)): sha(p) for p in run.rglob('*') if p.is_file()},
                runtime_freeze_sha256=sha(FREEZE), source_sha256=sha(Path(__file__)))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--run', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError('no overwrite')
    result = summarize(args.run)
    with args.output.open('x', encoding='utf-8', newline='\n') as handle:
        json.dump(result, handle, indent=2)
    print(json.dumps({key: value for key, value in result.items() if key != 'input_sha256'}))


if __name__ == '__main__':
    main()
