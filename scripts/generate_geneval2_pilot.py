"""Frozen original-paper generator arms with atomic per-image checkpoints.

Canary processes the first and last frozen prompt; later --resume processes the
rest without replacing canary images. No judging or human labels influence seeds.
"""
import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import time
import uuid

try:
    from .run_geneval2_scores import SAFE_ID, digest, file_hash, publish
except ImportError:
    from run_geneval2_scores import SAFE_ID, digest, file_hash, publish


def prepare(panel: list[dict], definition: dict, key: str) -> list[dict]:
    ids = [row['prompt_id'] for row in panel]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError('empty/duplicate prompt IDs')
    tasks = []
    for row in panel:
        if not SAFE_ID.fullmatch(row['prompt_id']):
            raise ValueError('unsafe prompt ID')
        tasks.append({'sample_id': key+'-'+row['prompt_id'], 'prompt_id': row['prompt_id'],
                      'prompt': row['prompt'], 'seed': 6910+row['source_row_index_0based'],
                      'generator': definition['model']+'@'+definition['revision']})
    return tasks


def load_record(folder: Path, fingerprint: str, task: dict):
    if not folder.exists():
        return None
    record = json.loads((folder/'record.json').read_text(encoding='utf-8'))
    if record.get('fingerprint') != fingerprint or record.get('task') != task:
        raise ValueError('generation checkpoint provenance mismatch')
    if record['image_sha256'] != file_hash(folder/'image.png'):
        raise ValueError('generation image integrity mismatch')
    if record['record_hash'] != digest({k: v for k, v in record.items() if k != 'record_hash'}):
        raise ValueError('generation record integrity mismatch')
    return record


def runtime_signature(runtime: dict) -> str:
    """Canonicalize only Diffusers' unordered default-parameter-name metadata."""
    normalized = json.loads(json.dumps(runtime))
    scheduler = normalized.get('scheduler_config', {})
    if '_use_default_values' in scheduler:
        names = scheduler['_use_default_values']
        if not isinstance(names, list) or any(not isinstance(name, str) for name in names):
            raise ValueError('unexpected default-parameter metadata')
        scheduler['_use_default_values'] = sorted(names)
    return digest(normalized)


def commit_image(samples: Path, task: dict, fingerprint: str, image, details: dict):
    folder = samples/task['sample_id']
    if folder.exists():
        raise FileExistsError(folder)
    pending = samples/(task['sample_id']+'.pending-'+uuid.uuid4().hex)
    pending.mkdir()
    path = pending/'image.png'
    image.save(path, format='PNG')
    with path.open('r+b') as stream:
        os.fsync(stream.fileno())
    record = {'fingerprint': fingerprint, 'task': task, 'image_sha256': file_hash(path), **details}
    record['record_hash'] = digest(record)
    with (pending/'record.json').open('x', encoding='utf-8') as stream:
        json.dump(record, stream, indent=2, ensure_ascii=False, allow_nan=False)
        stream.flush()
        os.fsync(stream.fileno())
    # Atomic publication of image+receipt together; existing nonempty dirs refuse overwrite.
    os.rename(pending, folder)
    return record


class Generator:
    def __init__(self, definition: dict, local: Path):
        import torch
        import diffusers
        if not torch.cuda.is_available():
            raise RuntimeError('GPU batch allocation required')
        self.torch = torch
        self.definition = definition
        pipeline = getattr(diffusers, definition['pipeline'])
        kwargs = {'torch_dtype': getattr(torch, definition['dtype']), 'local_files_only': True,
                  'use_safetensors': True}
        if definition['variant']:
            kwargs['variant'] = definition['variant']
        self.pipe = pipeline.from_pretrained(str(local), **kwargs)
        if definition['offload']:
            self.pipe.enable_model_cpu_offload()
        else:
            self.pipe.to('cuda')
        self.runtime = {'torch': torch.__version__, 'diffusers': diffusers.__version__,
                        'transformers': importlib.metadata.version('transformers'),
                        'python': platform.python_version(), 'gpu': torch.cuda.get_device_name(0),
                        'scheduler': type(self.pipe.scheduler).__name__,
                        'scheduler_config': dict(self.pipe.scheduler.config)}

    def generate(self, task):
        torch = self.torch
        kwargs = {'prompt': task['prompt'], 'negative_prompt': self.definition['negative_prompt'],
                  'width': self.definition['width'], 'height': self.definition['height'],
                  'num_inference_steps': self.definition['steps'],
                  'generator': torch.Generator(device='cuda').manual_seed(task['seed'])}
        for name in ('guidance_scale', 'true_cfg_scale'):
            if name in self.definition:
                kwargs[name] = self.definition[name]
        torch.cuda.reset_peak_memory_stats()
        torch.cuda.synchronize()
        started = time.perf_counter()
        image = self.pipe(**kwargs).images[0]
        torch.cuda.synchronize()
        return image, {'generation_seconds': time.perf_counter()-started,
                       'peak_memory_bytes': torch.cuda.max_memory_allocated(), 'image_size': list(image.size)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--panel', type=Path, required=True)
    parser.add_argument('--model-key', choices=('sdxl', 'qwen_image'), required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--canary', action='store_true')
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    freeze = json.loads(args.freeze.read_text(encoding='utf-8'))
    if file_hash(args.panel) != freeze['panel_sha256']:
        raise ValueError('frozen pilot panel mismatch')
    definition = freeze['models'][args.model_key]
    panel = json.loads(args.panel.read_text(encoding='utf-8'))
    tasks = prepare(panel, definition, args.model_key)
    config = {'source_sha256': file_hash(Path(__file__)),
              'helper_sha256': file_hash(Path(__file__).with_name('run_geneval2_scores.py')),
              'freeze_sha256': file_hash(args.freeze), 'panel_sha256': file_hash(args.panel),
              'definition': definition, 'tasks': tasks}
    fingerprint = digest(config)
    expected = {'fingerprint': fingerprint, 'config': config}
    if args.resume:
        if json.loads((args.output/'run.json').read_text(encoding='utf-8')) != expected:
            raise ValueError('generation configuration changed; new run required')
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        (args.output/'samples').mkdir()
        publish(args.output/'run.json', expected)
    selected = [tasks[0], tasks[-1]] if args.canary and len(tasks) > 1 else tasks
    backend = None
    for task in selected:
        folder = args.output/'samples'/task['sample_id']
        if load_record(folder, fingerprint, task) is not None:
            continue
        if backend is None:
            local = args.cache/args.model_key/definition['revision']
            if not (local/'model_index.json').is_file():
                raise ValueError('verified local model cache is not ready')
            backend = Generator(definition, local)
            runtime = args.output/'runtime.json'
            if runtime.exists():
                if runtime_signature(json.loads(runtime.read_text(encoding='utf-8'))) != runtime_signature(backend.runtime):
                    raise ValueError('generation runtime changed')
            else:
                publish(runtime, backend.runtime)
        try:
            image, details = backend.generate(task)
            commit_image(args.output/'samples', task, fingerprint, image, details)
        except Exception as exc:
            publish(args.output/('failure-'+uuid.uuid4().hex+'.json'), {
                'task': task, 'fingerprint': fingerprint, 'error_type': type(exc).__name__, 'message': str(exc)})
            raise
        print(json.dumps({'stage': 'image_complete', 'sample_id': task['sample_id'], **details}), flush=True)
    records = []
    for task in tasks:
        record = load_record(args.output/'samples'/task['sample_id'], fingerprint, task)
        if record:
            records.append({'sample_id': task['sample_id'], 'prompt_id': task['prompt_id'],
                            'generator': task['generator'], 'image_path': task['sample_id']+'/image.png',
                            'image_sha256': record['image_sha256'], 'seed': task['seed']})
    manifest = args.output/('manifest-'+str(len(records))+'.json')
    if manifest.exists():
        if json.loads(manifest.read_text(encoding='utf-8')) != records:
            raise ValueError('manifest content changed')
    else:
        publish(manifest, records)
    print(json.dumps({'completed': len(records), 'planned': len(tasks), 'manifest': str(manifest)}), flush=True)


if __name__ == '__main__':
    main()
