"""Offline technical gate for pilot canaries/full runs, not image correctness."""
import argparse
import json
from pathlib import Path

try:
    from .run_geneval2_scores import digest, file_hash, publish
except ImportError:
    from run_geneval2_scores import digest, file_hash, publish


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify(run: Path, panel_path: Path, freeze_path: Path, model_key: str, source: Path, helper: Path):
    receipt = json.loads((run/'run.json').read_text(encoding='utf-8'))
    config = receipt['config']
    require(digest(config) == receipt['fingerprint'], 'generation fingerprint mismatch')
    require(config['source_sha256'] == file_hash(source), 'generation source mismatch')
    require(config['helper_sha256'] == file_hash(helper), 'generation helper mismatch')
    require(config['panel_sha256'] == file_hash(panel_path), 'panel mismatch')
    require(config['freeze_sha256'] == file_hash(freeze_path), 'freeze mismatch')
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    definition = freeze['models'][model_key]
    require(config['definition'] == definition, 'model definition mismatch')
    panel = json.loads(panel_path.read_text(encoding='utf-8'))
    tasks = config['tasks']
    expected_tasks = [{'sample_id': model_key+'-'+row['prompt_id'], 'prompt_id': row['prompt_id'],
                       'prompt': row['prompt'], 'seed': 6910+row['source_row_index_0based'],
                       'generator': definition['model']+'@'+definition['revision']} for row in panel]
    require(tasks == expected_tasks, 'seed/prompt/generator grid mismatch')
    require(len({t['sample_id'] for t in tasks}) == len(tasks), 'duplicate task IDs')
    from PIL import Image
    complete, missing, uniform, manifest_rows = [], [], [], []
    total_seconds = 0.0
    peak_memory = 0
    for task in tasks:
        folder = run/'samples'/task['sample_id']
        if not folder.exists():
            missing.append(task['sample_id'])
            continue
        record = json.loads((folder/'record.json').read_text(encoding='utf-8'))
        require(record['fingerprint'] == receipt['fingerprint'] and record['task'] == task, 'record provenance mismatch')
        require(record['record_hash'] == digest({k: v for k, v in record.items() if k != 'record_hash'}), 'record hash mismatch')
        require(record['image_sha256'] == file_hash(folder/'image.png'), 'image checksum mismatch')
        with Image.open(folder/'image.png') as image:
            require(image.format == 'PNG', 'image is not PNG')
            require(list(image.size) == [definition['width'], definition['height']] == record['image_size'], 'image dimensions mismatch')
            image.verify()
        with Image.open(folder/'image.png') as image:
            if all(low == high for low, high in image.convert('RGB').getextrema()):
                uniform.append(task['sample_id'])
        total_seconds += record['generation_seconds']
        peak_memory = max(peak_memory, record['peak_memory_bytes'])
        complete.append(task['sample_id'])
        manifest_rows.append({'sample_id': task['sample_id'], 'prompt_id': task['prompt_id'],
                              'generator': task['generator'], 'image_path': task['sample_id']+'/image.png',
                              'image_sha256': record['image_sha256'], 'seed': task['seed']})
    manifest = run/('manifest-'+str(len(complete))+'.json')
    require(manifest.exists(), 'completed grid manifest missing')
    require(json.loads(manifest.read_text(encoding='utf-8')) == manifest_rows, 'manifest alignment mismatch')
    canary_ids = {tasks[0]['sample_id'], tasks[-1]['sample_id']}
    return {'scope': 'technical_generation_gate_not_human_prompt_correctness',
            'fingerprint': receipt['fingerprint'], 'model_key': model_key,
            'planned': len(tasks), 'completed': len(complete), 'missing_sample_ids': missing,
            'uniform_images_requiring_inspection': uniform, 'complete': not missing,
            'canary_ready_for_expansion': canary_ids.issubset(set(complete)) and not uniform,
            'summed_generation_seconds': total_seconds, 'peak_memory_bytes': peak_memory,
            'verifier_sha256': file_hash(Path(__file__))}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('run', 'panel', 'freeze', 'source', 'helper', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument('--model-key', choices=('sdxl', 'qwen_image'), required=True)
    args = parser.parse_args()
    result = verify(args.run, args.panel, args.freeze, args.model_key, args.source, args.helper)
    publish(args.output, result)
    print(json.dumps(result, ensure_ascii=False))
