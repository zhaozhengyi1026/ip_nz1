"""Download only frozen public model files on a batch node, with resume and hashes.

Standard library only. No GPU or Hugging Face authentication is required. Retains
partial files; never deletes or overwrites a completed cache target.
"""
import argparse
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import time
import urllib.error
import urllib.request
import uuid


def check_file(path: Path, entry: dict) -> bool:
    if not path.is_file() or path.stat().st_size != entry['size']:
        return False
    if 'sha256' in entry:
        checksum = hashlib.sha256()
        expected = entry['sha256']
    else:
        checksum = hashlib.sha1()
        checksum.update(f"blob {entry['size']}\0".encode())
        expected = entry['git_blob_sha1']
    with path.open('rb') as stream:
        for data in iter(lambda: stream.read(4*1024*1024), b''):
            checksum.update(data)
    return checksum.hexdigest() == expected


def safe_target(root: Path, relative: str) -> Path:
    parts = PurePosixPath(relative)
    if parts.is_absolute() or '..' in parts.parts or '\\' in relative or not parts.parts:
        raise ValueError('unsafe model filename')
    target = root.joinpath(*parts.parts)
    if not target.resolve().is_relative_to(root.resolve()):
        raise ValueError('model filename escapes cache')
    return target


def download_file(url: str, target: Path, entry: dict, attempts: int = 3) -> dict:
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        if not check_file(target, entry):
            raise ValueError(f'completed cache checksum mismatch: {entry["path"]}')
        return {'path': entry['path'], 'status': 'verified_cached', 'bytes': entry['size']}
    partials = [p for p in target.parent.glob(target.name+'.download-*.part') if p.stat().st_size <= entry['size']]
    partial = max(partials, key=lambda p: p.stat().st_size) if partials else target.with_name(target.name+'.download-'+uuid.uuid4().hex+'.part')
    if partial.exists() and check_file(partial, entry):
        os.link(partial, target)
        return {'path': entry['path'], 'status': 'published_verified_partial', 'bytes': entry['size']}
    for attempt in range(attempts):
        offset = partial.stat().st_size if partial.exists() else 0
        headers = {'User-Agent': 'ip-nz1-public-model-download'}
        if offset:
            headers['Range'] = f'bytes={offset}-'
        try:
            request = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(request, timeout=90) as response:
                status = response.status
                if offset and status == 200:
                    # Server ignored Range: retain previous file and start another.
                    partial = target.with_name(target.name+'.download-'+uuid.uuid4().hex+'.part')
                    offset = 0
                elif offset and (status != 206 or not response.headers.get('Content-Range', '').startswith(f'bytes {offset}-')):
                    raise ValueError('incorrect resume range')
                elif not offset and status not in (200, 206):
                    raise ValueError('unexpected download status')
                mode = 'ab' if offset else 'xb'
                if not offset and partial.exists():
                    partial = target.with_name(target.name+'.download-'+uuid.uuid4().hex+'.part')
                last_report = time.monotonic()
                with partial.open(mode) as stream:
                    total = offset
                    while True:
                        block = response.read(4*1024*1024)
                        if not block:
                            break
                        total += len(block)
                        if total > entry['size']:
                            raise ValueError('response exceeds frozen size')
                        stream.write(block)
                        if time.monotonic()-last_report > 30:
                            print(json.dumps({'stage': 'downloading', 'file': entry['path'], 'bytes': total, 'expected': entry['size']}), flush=True)
                            last_report = time.monotonic()
                    stream.flush()
                    os.fsync(stream.fileno())
            if partial.stat().st_size < entry['size']:
                raise OSError('incomplete transfer; retain prefix for range retry')
            if not check_file(partial, entry):
                raise ValueError('downloaded size or checksum mismatch')
            os.link(partial, target)
            return {'path': entry['path'], 'status': 'downloaded_verified', 'bytes': entry['size'], 'resumed_offset': offset}
        except (urllib.error.URLError, TimeoutError, OSError) as error:
            if attempt+1 == attempts:
                raise
            print(json.dumps({'stage': 'retry', 'file': entry['path'], 'error_type': type(error).__name__, 'next_attempt': attempt+2}), flush=True)
    raise RuntimeError('unreachable')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--freeze', type=Path, required=True)
    parser.add_argument('--cache', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--model-key', choices=('sdxl', 'qwen_image'))
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    freeze = json.loads(args.freeze.read_text(encoding='utf-8'))
    print(json.dumps({'stage': 'started', 'timestamp_utc': datetime.now(timezone.utc).isoformat(),
                      'freeze_sha256': hashlib.sha256(args.freeze.read_bytes()).hexdigest()}), flush=True)
    for key, definition in freeze['models'].items():
        if args.model_key and key != args.model_key:
            continue
        root = args.cache/key/definition['revision']
        records = []
        for entry in definition['files']:
            url = f"https://huggingface.co/{definition['model']}/resolve/{definition['revision']}/{entry['path']}"
            result = download_file(url, safe_target(root, entry['path']), entry)
            records.append(result)
            print(json.dumps({'model_key': key, **result}), flush=True)
        result = {'model': definition['model'], 'revision': definition['revision'], 'files': records,
                  'verified_bytes': sum(r['bytes'] for r in records), 'root': str(root)}
        with (args.output/(key+'-verified.json')).open('x', encoding='utf-8') as stream:
            json.dump(result, stream, indent=2)
        print(json.dumps({'stage': 'model_ready', 'model_key': key, 'verified_bytes': result['verified_bytes']}), flush=True)


if __name__ == '__main__':
    main()
