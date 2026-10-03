"""Add measured runtime checks to new copies of immutable completed scores."""
import argparse
import copy
import hashlib
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def augment(original, repeated, batch, expected_rows):
    """Reference original scores; never replace them with fresh measurements."""
    if original.get('determinism_repeat') is not None or original.get('batch_consistency') is not None:
        raise ValueError('original already contains checks')
    results = original['results']
    if len(results) != len(expected_rows) or original['failures']:
        raise ValueError('incomplete original holistic output')
    if [r['sample_id'] for r in results] != [r['sample_id'] for r in expected_rows]:
        raise ValueError('original result order/membership mismatch')
    for result, row in zip(results, expected_rows):
        for key in ('sample_id', 'prompt_group', 'generator', 'img_path'):
            if result[key] != row[key]:
                raise ValueError('original result identity mismatch')
    if repeated['sample_id'] != results[0]['sample_id']:
        raise ValueError('repeat must target first frozen sample')
    if batch['batch_size'] != 2 or [r['sample_id'] for r in batch['scores']] != [r['sample_id'] for r in results[:2]]:
        raise ValueError('batch must target first two frozen samples')
    out = copy.deepcopy(original)
    out['determinism_repeat'] = dict(sample_id=results[0]['sample_id'],
        first_score=results[0]['normalized_yes_probability'],
        repeat_score=repeated['normalized_yes_probability'],
        absolute_difference=abs(results[0]['normalized_yes_probability']-repeated['normalized_yes_probability']),
        same_generated_token_ids=results[0]['generated_token_ids']==repeated['generated_token_ids'])
    out['batch_consistency'] = copy.deepcopy(batch)
    for measured, result in zip(out['batch_consistency']['scores'], results[:2]):
        measured['single_score'] = result['normalized_yes_probability']
        measured['absolute_difference'] = abs(measured['normalized_yes_probability']-measured['single_score'])
    out['batch_consistency']['maximum_absolute_difference'] = max(r['absolute_difference'] for r in out['batch_consistency']['scores'])
    assert out['results'] == original['results'] and out['failures'] == original['failures']
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--production-dir', type=Path, required=True)
    p.add_argument('--output-dir', type=Path, required=True)
    args = p.parse_args()
    if args.output_dir.exists():
        raise FileExistsError('new recovery directory required')
    from freeze_followup_inference_sources import sources, commands
    freeze_path = ROOT/'Temp/followup-inference-source-freeze.json'
    freeze = json.loads(freeze_path.read_text())
    if freeze['files'] != sources(ROOT) or freeze['commands'] != commands():
        raise ValueError('frozen inference sources/commands changed')
    import run_holistic_smoke as h
    h.QUESTION = h.ORIGINAL_QUESTION
    manifest = ROOT/'research/artifacts/fixed_pipeline_followup_manifest.csv'
    rows = h.load_manifest(manifest)
    runtime = json.loads((args.production_dir/'runtime.json').read_text())
    if runtime['human_labels_read'] is not False or runtime['input_sha256']['source_freeze'] != sha(freeze_path):
        raise ValueError('production provenance mismatch')
    if runtime['image_validation'].get('pixel_decoded_rows') != 2600 or len(rows) != 2600:
        raise ValueError('production input gate missing')
    if any(sha(ROOT/path) != digest for path, digest in runtime['additional_sources'].items()):
        raise ValueError('production additional sources changed')
    originals = {}
    for name in ('qwen_holistic','gemma_holistic'):
        path = args.production_dir/(name.replace('_','-')+'.json')
        original = json.loads(path.read_text())
        command = freeze['commands'][name]
        if (original['model_id'] != command[command.index('--model')+1]
            or original['revision'] != command[command.index('--revision')+1]
            or original['manifest_sha256'] != sha(manifest)
            or original['question_template'] != h.ORIGINAL_QUESTION
            or original['dtype'] != 'bfloat16' or original['max_new_tokens'] != 8
            or original['torch_version'] != h.torch.__version__
            or original['transformers_version'] != h.transformers.__version__):
            raise ValueError('original model/template/runtime mismatch')
        originals[name] = (path, original)
    args.output_dir.mkdir(parents=True)
    receipt = dict(human_labels_read=False, scoring_results_changed=False,
        limitation='Post-production first-sample repeat and first-two-sample batch checks; not full-dataset repeatability.',
        source_sha256=sha(Path(__file__)), production_runtime_sha256=sha(args.production_dir/'runtime.json'), checks={})
    for name, (path, original) in originals.items():
        h.torch.manual_seed(0)
        h.torch.cuda.manual_seed_all(0)
        started = time.perf_counter()
        processor = h.AutoProcessor.from_pretrained(original['model_id'],revision=original['revision'])
        processor.tokenizer.padding_side = 'left'
        model = h.load_model(original['model_id'],original['revision'])
        h.torch.cuda.synchronize()
        load_seconds = time.perf_counter()-started
        variants = h.token_variant_map(processor.tokenizer)
        yes = h.unique_ids(variants,h.YES_VARIANTS)
        no = h.unique_ids(variants,h.NO_VARIANTS)
        if (yes != original['yes_token_ids_deduplicated'] or no != original['no_token_ids_deduplicated']
            or variants != original['answer_token_variants']):
            raise ValueError('answer tokenizer changed')
        image_root = ROOT/'data/evalmuse_followup_2600/images'
        repeated = h.score_one(model,processor,rows[0],h.safe_image_path(image_root,rows[0]['img_path']),yes,no,8)
        batch = h.score_batch(model,processor,rows[:2],image_root,yes,no)
        derived = augment(original,repeated,batch,rows)
        derived['runtime_check_completion'] = dict(original_artifact_sha256=sha(path),
            original_runtime_sha256=sha(args.production_dir/'runtime.json'), scoring_results_changed=False,
            check_load_seconds=load_seconds, repeat_measurement=repeated, measured_batch=batch,
            timing_policy='Check timings are separate; original production result timings unchanged.')
        output = args.output_dir/path.name
        with output.open('x',encoding='utf-8') as handle:
            json.dump(derived,handle,indent=2,ensure_ascii=False)
        receipt['checks'][name] = dict(original_sha256=sha(path),derived_sha256=sha(output),
            load_seconds=load_seconds,repeat=repeated,batch=batch,scored_images=3)
        del model, processor
        h.torch.cuda.empty_cache()
    with (args.output_dir/'check-completion-receipt.json').open('x') as handle:
        json.dump(receipt,handle,indent=2)
    print('Measured checks completed; original scores unchanged.',flush=True)


if __name__ == '__main__':
    main()
