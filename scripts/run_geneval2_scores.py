"""Pinned, query-checkpointed GenEval2 scoring. No model imports until inference.

Matches the audited upstream scoring logic, not an assurance of bitwise GPU parity.
Never substitutes synthetic output for real inference. One writer per output run.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import time
import uuid

try:
    from .audit_geneval2_reproduction import MODEL_REVISION, UPSTREAM_COMMIT, YES, answers, inspect_data
except ImportError:
    from audit_geneval2_reproduction import MODEL_REVISION, UPSTREAM_COMMIT, YES, answers, inspect_data

MODEL = 'Qwen/Qwen3-VL-8B-Instruct'
SAFE_ID = re.compile(r'^[A-Za-z0-9_-]+$')


def digest(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def file_hash(path: Path) -> str:
    h = hashlib.sha256()
    with path.open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            h.update(block)
    return h.hexdigest()


def publish(path: Path, value) -> None:
    """Fsync then exclusive hard-link publication; interrupted pending files retained.

    Requires a filesystem supporting hard links (NTFS/Linux scratch). A pre-existing
    target is never replaced. Pending files intentionally remain as write receipts.
    """
    pending = path.with_name(path.name+'.pending-'+uuid.uuid4().hex)
    with pending.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n')
        stream.flush()
        os.fsync(stream.fileno())
    os.link(pending, path)


def make_tasks(panel: list[dict], manifest: list[dict], image_root: Path) -> list[dict]:
    if any('panel_schema' in row for row in panel):
        try:
            from .prepare_geneval2_challenge import validate_panel
        except ImportError:
            from prepare_geneval2_challenge import validate_panel
        validate_panel(panel)
    else:
        inspect_data(panel)
    by_id = {r['prompt_id']: r for r in panel}
    if len(by_id) != len(panel):
        raise ValueError('duplicate prompt IDs')
    seen = set()
    pairs = set()
    tasks = []
    root = image_root.resolve()
    for record in manifest:
        sample_id = record['sample_id']
        if not isinstance(sample_id, str) or not SAFE_ID.fullmatch(sample_id) or sample_id in seen:
            raise ValueError('invalid/duplicate sample ID')
        seen.add(sample_id)
        prompt_id = record['prompt_id']
        if prompt_id not in by_id:
            raise ValueError('unknown prompt ID')
        generator = record['generator']
        if not isinstance(generator, str) or not generator.strip():
            raise ValueError('generator provenance required')
        pair = (prompt_id, generator)
        if pair in pairs:
            raise ValueError('duplicate prompt/generator; multi-seed protocol not enabled')
        pairs.add(pair)
        relative = Path(record['image_path'])
        path = (root/relative).resolve()
        if relative.is_absolute() or not path.is_relative_to(root) or not path.is_file():
            raise ValueError('unsafe or missing image')
        row = by_id[prompt_id]
        # Keep upstream's double-format behavior; unsupported braces fail before GPU load.
        holistic = ('Does this image show "{}"? Answer the question with Yes or No.'.format(row['prompt'])).format(row['prompt'])
        task = {'sample_id': sample_id, 'prompt_id': prompt_id, 'generator': generator,
                'image_sha256': file_hash(path), 'image_path': str(path),
                'atom_count': row['atom_count'], 'skills': row['skills'], 'queries': []}
        task['queries'].append({'query_id': 'holistic', 'text': holistic, 'aliases': YES.copy(), 'answer': 'Yes'})
        for i, (question, answer) in enumerate(row['vqa_list']):
            task['queries'].append({'query_id': f'atom-{i:02d}', 'text': question+' Answer in one word.',
                                    'aliases': answers(question, answer), 'answer': answer})
        tasks.append(task)
    if not tasks:
        raise ValueError('empty image manifest')
    return tasks


def score_candidates(pred: str, aliases: list[str], token_ids: list[list[int]], masses: dict[int, float]) -> dict:
    if len(aliases) != len(token_ids) or any(not ids for ids in token_ids):
        raise ValueError('invalid alias tokens')
    if any(isinstance(p, bool) or not isinstance(p, (int, float)) or not math.isfinite(p) or not 0 <= p <= 1 for p in masses.values()):
        raise ValueError('invalid token mass')
    # Upstream takes the first token, retaining repeated IDs if any.
    official = sum(masses[ids[0]] for ids in token_ids)
    corrected_ids = sorted({ids[0] for ids in token_ids if len(ids) == 1})
    if not corrected_ids:
        raise ValueError('no single-token aliases')
    return {'official_soft': official, 'single_token_soft': sum(masses[t] for t in corrected_ids),
            'official_hard': int(pred.lower() in aliases),
            'normalized_hard': int(pred.strip().casefold() in {s.strip().casefold() for s in aliases}),
            'excluded_multitoken_aliases': [s for s, ids in zip(aliases, token_ids) if len(ids) != 1]}


def aggregate(values: list[float]) -> dict:
    if not values or any(isinstance(x, bool) or not math.isfinite(x) or x < 0 for x in values):
        raise ValueError('empty/invalid scores')
    return {'am': sum(values)/len(values), 'gm': 0.0 if 0 in values else math.exp(sum(math.log(x) for x in values)/len(values))}


def read_checkpoint(path: Path, fingerprint: str, query: dict, identity: dict) -> dict | None:
    if not path.exists():
        return None
    value = json.loads(path.read_text(encoding='utf-8'))
    if value.get('fingerprint') != fingerprint or value.get('query') != query or value.get('identity') != identity:
        raise ValueError(f'checkpoint provenance mismatch: {path}')
    calculated = score_candidates(value['prediction'], query['aliases'], value['token_ids'],
                                   {int(k): v for k, v in value['token_masses'].items()})
    if calculated != value['scores']:
        raise ValueError('checkpoint score mismatch')
    if value.get('record_hash') != digest({k: v for k, v in value.items() if k != 'record_hash'}):
        raise ValueError('checkpoint integrity mismatch')
    return value


class QwenBackend:
    def __init__(self):
        import torch
        import transformers
        from transformers import AutoProcessor, Qwen3VLForConditionalGeneration
        if not torch.cuda.is_available():
            raise RuntimeError('GPU batch allocation required; CPU inference is not enabled')
        self.torch = torch
        self.processor = AutoProcessor.from_pretrained(MODEL, revision=MODEL_REVISION)
        self.model = Qwen3VLForConditionalGeneration.from_pretrained(
            MODEL, revision=MODEL_REVISION, dtype='auto', device_map='auto').eval()
        self.environment = {'torch': torch.__version__, 'transformers': transformers.__version__,
                            'cuda': torch.version.cuda, 'python': platform.python_version(),
                            'gpu': torch.cuda.get_device_name() if torch.cuda.is_available() else None}

    def run(self, query: dict, image_path: str) -> dict:
        torch = self.torch
        tokenizer = self.processor.tokenizer
        # Do not silently change add_special_tokens from the upstream default.
        ids = [tokenizer.encode(s) for s in query['aliases']]
        messages = [{'role': 'user', 'content': [{'type': 'image', 'image': image_path},
                                                {'type': 'text', 'text': query['text']}]}]
        inputs = self.processor.apply_chat_template(messages, tokenize=True, add_generation_prompt=True,
                                                     return_dict=True, return_tensors='pt').to(self.model.device)
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        started = time.perf_counter()
        with torch.inference_mode():
            output = self.model.generate(**inputs, max_new_tokens=1, do_sample=False,
                                         output_scores=True, return_dict_in_generate=True)
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        elapsed = time.perf_counter()-started
        probs = torch.nn.functional.softmax(output.scores[0], dim=-1)
        masses = {t: probs[0, t].item() for t in {s[0] for s in ids}}
        prediction = self.processor.batch_decode([torch.argmax(probs)])[0]
        return {'prediction': prediction, 'token_ids': ids, 'token_masses': {str(k): v for k, v in masses.items()},
                'scores': score_candidates(prediction, query['aliases'], ids, masses),
                'inference_seconds': elapsed}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--panel', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, required=True, help='JSON list: sample_id,prompt_id,generator,image_path')
    parser.add_argument('--image-root', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    parser.add_argument('--check-only', action='store_true', help='validate inputs; never load model or create outputs')
    args = parser.parse_args()
    panel = json.loads(args.panel.read_text(encoding='utf-8'))
    manifest = json.loads(args.manifest.read_text(encoding='utf-8'))
    tasks = make_tasks(panel, manifest, args.image_root)
    config = {'schema_version': 1, 'model': MODEL, 'revision': MODEL_REVISION, 'upstream': UPSTREAM_COMMIT,
              'runner_sha256': file_hash(Path(__file__)), 'helpers_sha256': file_hash(Path(__file__).with_name('audit_geneval2_reproduction.py')),
              'panel_sha256': file_hash(args.panel), 'manifest_sha256': file_hash(args.manifest),
              'tasks': [{k: v for k, v in t.items() if k != 'image_path'} for t in tasks]}
    if panel and panel[0].get('panel_schema'):
        config['panel_schema'] = panel[0]['panel_schema']
        config['challenge_validator_sha256'] = file_hash(Path(__file__).with_name('prepare_geneval2_challenge.py'))
    fingerprint = digest(config)
    if args.check_only:
        print(json.dumps({'mode': 'validation_only', 'images': len(tasks),
                          'queries': sum(len(t['queries']) for t in tasks), 'fingerprint': fingerprint}))
        return
    if args.resume:
        prior = json.loads((args.output/'run.json').read_text(encoding='utf-8'))
        if prior != {'fingerprint': fingerprint, 'config': config}:
            raise ValueError('run inputs/code changed; start a new output run')
    else:
        args.output.mkdir(parents=True, exist_ok=False)
        publish(args.output/'run.json', {'fingerprint': fingerprint, 'config': config})
    backend = None
    summaries = []
    for task in tasks:
        records = []
        identity = {k: task[k] for k in ('sample_id', 'prompt_id', 'generator', 'image_sha256')}
        for query in task['queries']:
            path = args.output/(task['sample_id']+'--'+query['query_id']+'.json')
            record = read_checkpoint(path, fingerprint, query, identity)
            if record is None:
                if backend is None:
                    backend = QwenBackend()
                    env_path = args.output/'runtime.json'
                    if env_path.exists():
                        if json.loads(env_path.read_text(encoding='utf-8')) != backend.environment:
                            raise ValueError('runtime changed across resume')
                    else:
                        publish(env_path, backend.environment)
                try:
                    result = backend.run(query, task['image_path'])
                except Exception as exc:
                    publish(args.output/('failure-'+uuid.uuid4().hex+'.json'), {
                        'sample_id': task['sample_id'], 'query': query, 'fingerprint': fingerprint,
                        'exception': type(exc).__name__, 'message': str(exc),
                        'timestamp_utc': datetime.now(timezone.utc).isoformat()})
                    raise
                record = {'fingerprint': fingerprint, 'identity': identity, 'query': query, **result}
                record['record_hash'] = digest(record)
                publish(path, record)
            records.append(record)
        atom_scores = [r['scores'] for r in records[1:]]
        summaries.append({'sample_id': task['sample_id'], 'prompt_id': task['prompt_id'], 'generator': task['generator'],
                          'official': {'vqascore': records[0]['scores']['official_soft'],
                                       'tifa': sum(s['official_hard'] for s in atom_scores)/len(atom_scores),
                                       **aggregate([s['official_soft'] for s in atom_scores])},
                          'sensitivity_single_token': {'vqascore': records[0]['scores']['single_token_soft'],
                                                       'normalized_tifa': sum(s['normalized_hard'] for s in atom_scores)/len(atom_scores),
                                                       **aggregate([s['single_token_soft'] for s in atom_scores])}})
        print(f"completed {task['sample_id']}", flush=True)
    publish(args.output/('summary-'+uuid.uuid4().hex+'.json'), {'fingerprint': fingerprint, 'images': summaries})


if __name__ == '__main__':
    main()
