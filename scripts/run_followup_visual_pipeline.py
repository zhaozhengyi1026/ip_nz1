"""Gate frozen follow-up visual inference and apply original development maps only."""
import argparse
import ast
import hashlib
import json
import platform
from pathlib import Path
import shutil
import sys
from PIL import Image
try:
    from .freeze_followup_inference_sources import ROOT, sources, commands
    from .prepare_atomic_claim_retry import read_manifest, validate_artifact
    from .validate_image_manifest import validate_images, safe_path
    from .run_followup_question_production import checked
    from .merge_atomic_claim_retries import merge_artifacts, load_with_hash
except ImportError:
    from freeze_followup_inference_sources import ROOT, sources, commands
    from prepare_atomic_claim_retry import read_manifest, validate_artifact
    from validate_image_manifest import validate_images, safe_path
    from run_followup_question_production import checked
    from merge_atomic_claim_retries import merge_artifacts, load_with_hash


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def decode_pixels(rows, image_root):
    for row in rows:
        with Image.open(safe_path(image_root,row['img_path'])) as image:
            image.load()
            if min(image.size) <= 0:
                raise ValueError('empty decoded image')
    return len(rows)


def verify_question_production(freeze_path, final_path, rows, final, validation):
    if final_path.name != 'questions-final.json':
        raise ValueError('only the final one-retry question artifact is eligible')
    parent = final_path.parent
    runtime = json.loads((parent/'runtime.json').read_text(encoding='utf-8'))
    if (runtime.get('source_freeze_sha256') != sha(freeze_path)
        or runtime.get('human_labels_read') is not False or runtime.get('image_inputs_read') is not False
        or runtime.get('retry_policy') != 'at most one retry for all initial structural failures; no template change'):
        raise ValueError('question production provenance mismatch')
    if not runtime.get('additional_sources') or any(
        sha(ROOT/p) != digest for p,digest in runtime['additional_sources'].items()):
        raise ValueError('question production sources changed')
    base = json.loads((parent/'questions.json').read_text(encoding='utf-8'))
    retry_rows, base_validation = validate_artifact(rows, base)
    if base_validation != json.loads((parent/'base-validation.json').read_text(encoding='utf-8')):
        raise ValueError('base question validation mismatch')
    retries = []
    if base['failures']:
        retry_path = parent/'retry-questions.json'
        retry = load_with_hash(retry_path)
        for key in ('pipeline','model_id','revision','dtype','claim_system_prompt',
                    'claim_repair_system_prompt','question_system_prompt'):
            if retry[2].get(key) != base.get(key):
                raise ValueError('retry question model/templates changed')
        validate_artifact(retry_rows, retry[2])
        retries.append(retry)
    if merge_artifacts(base,retries) != final:
        raise ValueError('final questions do not match exactly one complete original-policy retry')
    if validation != json.loads((parent/'final-validation.json').read_text(encoding='utf-8')):
        raise ValueError('final question validation mismatch')


def preflight(freeze_path, questions_path, report_path, image_root, output):
    if output.exists():
        raise FileExistsError('use a fresh job-specific output directory')
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    if freeze['files'] != sources(ROOT) or freeze['commands'] != commands():
        raise ValueError('frozen sources or commands changed')
    manifest = ROOT / 'research/artifacts/fixed_pipeline_followup_manifest.csv'
    _, rows = read_manifest(manifest)
    if len(rows) != 2600 or len({r['prompt_group'] for r in rows}) != 363:
        raise ValueError('unexpected frozen follow-up membership')
    questions = json.loads(questions_path.read_text(encoding='utf-8'))
    constants = {}
    for node in ast.parse((ROOT/'scripts/generate_atomic_claim_questions.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    constants[target.id] = node.value.value
    expected = dict(model_id=constants['DEFAULT_MODEL'], revision=constants['DEFAULT_REVISION'],
        pipeline='prompt_to_source_grounded_claims_to_questions', dtype='bfloat16',
        claim_system_prompt=constants['CLAIM_SYSTEM_PROMPT'],
        claim_repair_system_prompt=constants['CLAIM_REPAIR_SYSTEM_PROMPT'],
        question_system_prompt=constants['QUESTION_SYSTEM_PROMPT'])
    if any(questions.get(k) != v for k, v in expected.items()):
        raise ValueError('question model, schema or original templates changed')
    _, question_validation = validate_artifact(rows, questions)
    verify_question_production(freeze_path, questions_path, rows, questions, question_validation)
    image_validation = validate_images(manifest, image_root,
        json.loads(report_path.read_text(encoding='utf-8')))
    # Image.verify() checks file structure; explicitly load pixels as well.
    image_validation['pixel_decoded_rows'] = decode_pixels(rows,image_root)
    return freeze, question_validation, image_validation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source-freeze', type=Path, required=True)
    parser.add_argument('--questions', type=Path, required=True)
    parser.add_argument('--download-report', type=Path, required=True)
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    image_root = ROOT / 'data/evalmuse_followup_2600/images'
    freeze, qvalidation, ivalidation = preflight(args.source_freeze, args.questions,
        args.download_report, image_root, args.output_dir)
    import torch, transformers
    out = args.output_dir.resolve()
    out.mkdir(parents=True)
    shutil.copyfile(args.questions, out / 'questions-final.json')
    manifest = ROOT / 'research/artifacts/fixed_pipeline_followup_manifest.csv'
    execution = {name: [sys.executable if i == 0 else v.replace('{output}', str(out))
        for i, v in enumerate(freeze['commands'][name])]
        for name in ('qwen_holistic', 'gemma_holistic', 'atomic')}
    additional = ('scripts/run_followup_visual_pipeline.py', 'scripts/prepare_atomic_claim_retry.py',
        'scripts/validate_inference_bundle.py', 'scripts/build_raw_automatic_features.py',
        'scripts/apply_frozen_calibration.py', 'scripts/summarize_inference_costs.py',
        'scripts/merge_atomic_claim_retries.py',
        'superpod/followup_visual_pipeline.sbatch')
    runtime = dict(human_labels_read=False, python=platform.python_version(),
        torch=torch.__version__, transformers=transformers.__version__, cuda=torch.version.cuda,
        gpu=torch.cuda.get_device_name(0), commands=execution,
        input_sha256=dict(source_freeze=sha(args.source_freeze), questions=sha(args.questions),
            download_report=sha(args.download_report)),
        additional_sources={p: sha(ROOT / p) for p in additional},
        image_validation=ivalidation, question_validation=qvalidation)
    with (out / 'runtime.json').open('x', encoding='utf-8') as handle:
        json.dump(runtime, handle, indent=2)
    for command in execution.values():
        checked(command)
    qwen = '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'
    gemma = '96b6f1eccf38110c56df3a15bffe176da04bfd80'
    checked([sys.executable, 'scripts/validate_inference_bundle.py', '--manifest', str(manifest),
        '--qwen-holistic', str(out/'qwen-holistic.json'), '--gemma-holistic', str(out/'gemma-holistic.json'),
        '--atomic', str(out/'qwen-atomic.json'), '--questions', str(out/'questions-final.json'),
        '--report', str(out/'bundle-validation.json'), '--expected-rows', '2600',
        '--expected-question-records', str(qvalidation['record_count']),
        '--expected-question-failures', str(qvalidation['failure_count']),
        '--expected-qwen-revision', qwen, '--expected-atomic-revision', qwen,
        '--expected-question-revision', qwen, '--expected-gemma-revision', gemma,
        '--expected-qwen-model', 'Qwen/Qwen3-VL-8B-Instruct',
        '--expected-atomic-model', 'Qwen/Qwen3-VL-8B-Instruct',
        '--expected-gemma-model', 'google/gemma-3-12b-it',
        '--expected-question-sha256', sha(out/'questions-final.json')])
    checked([sys.executable, 'scripts/build_raw_automatic_features.py', '--manifest', str(manifest),
        '--judge-1', str(out/'qwen-holistic.json'), '--judge-2', str(out/'gemma-holistic.json'),
        '--atomic', str(out/'qwen-atomic.json'), '--questions', str(out/'questions-final.json'),
        '--validation-report', str(out/'bundle-validation.json'), '--expected-rows', '2600',
        '--output', str(out/'raw-features.csv'), '--receipt', str(out/'raw-receipt.json')])
    checked([sys.executable, 'scripts/apply_frozen_calibration.py',
        '--raw-features', str(out/'raw-features.csv'), '--calibration-receipt',
        'research/artifacts/evalmuse_replacement_400_calibration_receipt.json',
        '--expected-rows', '2600', '--output', str(out/'calibrated-features.csv'),
        '--receipt', str(out/'calibration-application.json')])
    checked([sys.executable, 'scripts/summarize_inference_costs.py',
        '--qwen-holistic', str(out/'qwen-holistic.json'), '--gemma-holistic', str(out/'gemma-holistic.json'),
        '--atomic', str(out/'qwen-atomic.json'), '--questions', str(out/'questions-final.json'),
        '--output', str(out/'cost-summary.json')])


if __name__ == '__main__':
    main()
