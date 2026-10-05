"""Freeze/execute the fixed 64-group same-input development cost pilot."""
import argparse
import csv
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

from prepare_genai_cost_pilot import select_rows

MANIFEST = Path('research/artifacts/genai_cost_pilot_manifest_2026-10-05.csv')
FREEZE = Path('research/artifacts/genai_cost_pilot_runtime_freeze_2026-10-05.json')
IMAGE_ROOT = Path('data/genai_development_20261005/images')
QWEN = ('Qwen/Qwen3-VL-8B-Instruct', '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b')
GEMMA = ('google/gemma-3-12b-it', '96b6f1eccf38110c56df3a15bffe176da04bfd80')
EXTRA = ('Qwen/Qwen3.8-27B', '1d4bf0f2ff6012fd82039f2fa52739d0dd7c60c0')
SOURCES = ('scripts/run_genai_cost_pilot.py', 'scripts/run_genai_timed_stage.py',
           'scripts/prepare_genai_cost_pilot.py', 'scripts/generate_atomic_claim_questions.py',
           'scripts/generate_atomic_questions.py', 'scripts/atomic_claims.py',
           'scripts/run_holistic_smoke.py', 'scripts/run_atomic_smoke.py',
           'scripts/exploratory_prompt_templates.py', 'scripts/validate_inference_bundle.py',
           'superpod/genai_cost_pilot.sbatch')


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def commands(smoke=False):
    specs = [('generation', QWEN, 'questions.json'), ('holistic', QWEN, 'qwen-holistic.json'),
             ('holistic', GEMMA, 'gemma-holistic.json'), ('atomic', QWEN, 'qwen-atomic.json'),
             ('extra', EXTRA, 'extra-holistic.json')]
    result = []
    for index, (stage, model, output) in enumerate(specs):
        command = ['scripts/run_genai_timed_stage.py', '--stage', stage,
                   '--trace-dir', f'trace-{index}', '--manifest',
                   'research/artifacts/genai_canary_manifest_2026-10-04.csv' if smoke else MANIFEST.as_posix(),
                   '--output', output, '--model', model[0], '--revision', model[1]]
        if stage == 'generation':
            command += ['--max-claim-tokens', '1536', '--max-question-tokens', '1536']
        else:
            command += ['--image-root', 'data/genai_canary_20261004/images' if smoke else IMAGE_ROOT.as_posix(),
                        '--question-template', 'original']
            if stage == 'atomic':
                command += ['--questions', 'questions.json', '--allow-question-generation-failures']
            else:
                command += ['--max-new-tokens', '8']
        result.append(command)
    return result


def validate_output(path, command, rows):
    artifact = json.loads(path.read_text(encoding='utf-8'))
    if artifact.get('model_id') != command[command.index('--model') + 1] or artifact.get('revision') != command[command.index('--revision') + 1]:
        raise ValueError('stage model lineage mismatch')
    stage = command[command.index('--stage') + 1]
    if stage == 'generation':
        from validate_inference_bundle import _question_groups
        errors = []
        _question_groups(artifact, {row['prompt_group']: row for row in rows}, errors)
        if errors:
            raise ValueError('invalid generation membership: ' + repr(errors))
    else:
        expected = {row['sample_id'] for row in rows}
        results = artifact['results']
        ids = [row['sample_id'] for row in results]
        failures = {row['sample_id'] for row in artifact['failures']}
        input_manifest = Path(command[command.index('--manifest') + 1])
        if len(ids) != len(set(ids)) or set(ids) | failures != expected or artifact.get('manifest_sha256') != sha(input_manifest):
            raise ValueError('stage image membership mismatch')
    return artifact


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--prepare', type=Path, help='fixed 384-image scope manifest')
    parser.add_argument('--source-manifest', type=Path)
    parser.add_argument('--acquisition', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--smoke', action='store_true', help='fixed previous four groups, new timing and extra interface')
    args = parser.parse_args()
    if args.prepare:
        if FREEZE.exists() or MANIFEST.exists():
            raise FileExistsError('pilot already frozen; no overwrite')
        if not args.source_manifest or not args.acquisition:
            parser.error('prepare requires source-manifest and acquisition')
        plan = json.loads(Path('research/artifacts/genai_development_input_plan_2026-10-04.json').read_text())
        split_path = Path('research/artifacts/genai_prompt_split_freeze_2026-10-04.json')
        if sha(args.source_manifest) != plan['manifest_sha256'] or sha(split_path) != plan['freeze_sha256']:
            raise ValueError('development lineage changed')
        with args.source_manifest.open(encoding='utf-8', newline='') as handle:
            expected = select_rows(list(csv.DictReader(handle)), json.loads(split_path.read_text()), plan['models'])
        with args.prepare.open(encoding='utf-8', newline='') as handle:
            rows = list(csv.DictReader(handle))
        if rows != expected:
            raise ValueError('scope differs from fixed 64-component rule')
        records = {r['sample_id']: r for r in
                   map(json.loads, (args.acquisition / 'progress.jsonl').read_text().splitlines())}
        images = []
        for row in rows:
            path = Path(row['img_path'])
            if path.is_absolute() or '..' in path.parts:
                raise ValueError('unsafe image input')
            record = records[row['sample_id']]
            if record['img_path'] != path.as_posix() or sha(args.acquisition / 'images' / path) != record['sha256']:
                raise ValueError('image receipt mismatch')
            images.append({key: record[key] for key in ('sample_id', 'img_path', 'sha256')})
        # Only after all 384 image checks succeed publish immutable run inputs.
        with MANIFEST.open('xb') as handle:
            handle.write(args.prepare.read_bytes())
        freeze = dict(status='development_cost_pilot_not_confirmation', manifest_sha256=sha(MANIFEST),
                      split_sha256=sha(split_path), images=images, commands=commands(), smoke_commands=commands(True),
                      smoke_manifest_sha256=sha('research/artifacts/genai_canary_manifest_2026-10-04.csv'),
                      sources={path: sha(path) for path in SOURCES},
                      protocol_sha256=sha('research/genai_cost_pilot_protocol_2026-10-05.md'),
                      rating_inputs_read_by_runner=False, development_ratings_previously_exposed=True,
                      original_Q_not_refitted=True, overall_development_gpu_hour_cap=4,
                      failed_token_counts_may_be_unavailable=True)
        with FREEZE.open('x', encoding='utf-8', newline='\n') as handle:
            json.dump(freeze, handle, indent=2)
        print(json.dumps(dict(frozen_images=len(images), freeze_sha256=sha(FREEZE))))
        return
    if args.output is None:
        parser.error('execution requires output')
    freeze = json.loads(FREEZE.read_text())
    for path, expected in freeze['sources'].items():
        if sha(path) != expected:
            raise ValueError('frozen source changed: ' + path)
    if (sha(MANIFEST) != freeze['manifest_sha256'] or commands() != freeze['commands']
            or commands(True) != freeze['smoke_commands']):
        raise ValueError('frozen runtime inputs changed')
    if sha('research/genai_cost_pilot_protocol_2026-10-05.md') != freeze['protocol_sha256']:
        raise ValueError('protocol changed')
    selected_manifest = Path(commands(args.smoke)[0][commands(args.smoke)[0].index('--manifest') + 1])
    if args.smoke and sha(selected_manifest) != freeze['smoke_manifest_sha256']:
        raise ValueError('smoke manifest changed')
    with selected_manifest.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    lookup = {row['sample_id']: row for row in freeze['images']}
    image_root = Path('data/genai_canary_20261004/images') if args.smoke else IMAGE_ROOT
    for row in rows:
        if lookup[row['sample_id']]['img_path'] != row['img_path'] or sha(image_root / row['img_path']) != lookup[row['sample_id']]['sha256']:
            raise ValueError('remote image mismatch')
    args.output.mkdir(parents=True, exist_ok=False)
    with (args.output / 'runtime.json').open('x') as handle:
        json.dump(dict(freeze_sha256=sha(FREEZE), image_hashes_checked=len(rows), smoke=args.smoke), handle)
    for command in commands(args.smoke):
        actual = command.copy()
        for flag in ('--trace-dir', '--output', '--questions'):
            if flag in actual:
                index = actual.index(flag) + 1
                actual[index] = (args.output / actual[index]).as_posix()
        started = time.perf_counter()
        process = subprocess.run([sys.executable, *actual], check=False)
        with (args.output / 'stages.jsonl').open('a') as handle:
            handle.write(json.dumps(dict(stage=command[command.index('--stage') + 1],
                                         wall_seconds=time.perf_counter() - started,
                                         returncode=process.returncode)) + '\n')
        if process.returncode not in (0, 2):
            raise RuntimeError('fatal stage failed; evidence preserved, no automatic retry')
        validate_output(Path(actual[actual.index('--output') + 1]), command, rows)
    with (args.output / 'complete.json').open('x') as handle:
        json.dump(dict(status='stages_finished_requires_numeric_cost_validation', images=len(rows)), handle)


if __name__ == '__main__':
    main()
