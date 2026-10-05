"""Resumable acquisition of the frozen development pool, without rating inputs."""
import argparse
import csv
import hashlib
import io
import json
import threading
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image
from fetch_genai_canary_images import RangeFile, REVISION


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def checked_member(row):
    path = Path(row['img_path'])
    if path.is_absolute() or '..' in path.parts or '\\' in row['img_path']:
        raise ValueError('unsafe member')
    if path.as_posix() != f"{row['generator']}/{row['prompt_group']}.jpeg":
        raise ValueError('unexpected member identity')
    return path


def verify_image(raw):
    with Image.open(io.BytesIO(raw)) as image:
        image.verify()
    with Image.open(io.BytesIO(raw)) as image:
        image.load()
        return image.size


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--reuse', type=Path, required=True)
    parser.add_argument('--resume', action='store_true')
    args = parser.parse_args()
    plan = json.loads(Path('research/artifacts/genai_development_input_plan_2026-10-04.json').read_text())
    if digest(args.manifest.read_bytes()) != plan['manifest_sha256']:
        raise ValueError('manifest changed')
    with args.manifest.open(encoding='utf-8', newline='') as handle:
        rows = list(csv.DictReader(handle))
    if len(rows) != 1932 or len({r['sample_id'] for r in rows}) != 1932:
        raise ValueError('unexpected development pool')
    for row in rows:
        checked_member(row)
        if row['experiment_pool'] != 'development' or row['generator'] not in plan['models']:
            raise ValueError('non-development input')
    args.output.mkdir(parents=True, exist_ok=args.resume)
    source = Path(__file__)
    identity = dict(manifest_sha256=plan['manifest_sha256'], revision=REVISION,
                    source_sha256=digest(source.read_bytes()),
                    range_source_sha256=digest(source.with_name('fetch_genai_canary_images.py').read_bytes()))
    state = args.output / 'identity.json'
    if state.exists():
        if json.loads(state.read_text()) != identity:
            raise ValueError('resume identity changed')
    else:
        with state.open('x') as handle:
            json.dump(identity, handle, indent=2)
    completed = {}
    progress = args.output / 'progress.jsonl'
    if progress.exists():
        for line in progress.read_text().splitlines():
            record = json.loads(line)
            completed[record['sample_id']] = record
    if not set(completed).issubset({r['sample_id'] for r in rows}):
        raise ValueError('foreign progress record')
    reuse = json.loads((args.reuse / 'receipt.json').read_text())
    if reuse['revision'] != REVISION or reuse['manifest_sha256'] != plan['manifest_sha256']:
        raise ValueError('reuse identity changed')
    reusable = {r['sample_id']: r for r in reuse['images']}
    lock = threading.Lock()

    def worker(model):
        selected = [r for r in rows if r['generator'] == model]
        pending = []
        for row in selected:
            path = checked_member(row)
            target = args.output / 'images' / path
            record = completed.get(row['sample_id'])
            if record:
                if record['img_path'] != path.as_posix() or digest(target.read_bytes()) != record['sha256']:
                    raise ValueError('completed image changed')
                continue
            pending.append(row)
        if not pending:
            return
        remote = RangeFile(f'https://huggingface.co/datasets/BaiqiL/GenAI-Bench-1600/resolve/{REVISION}/{model}.zip')
        with zipfile.ZipFile(remote) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)):
                raise ValueError('duplicate ZIP member')
            for row in pending:
                path = checked_member(row)
                info = archive.getinfo(path.as_posix())
                if info.is_dir() or info.file_size > 16_000_000:
                    raise ValueError('invalid member size')
                cached = reusable.get(row['sample_id'])
                if cached:
                    raw = (args.reuse / 'images' / path).read_bytes()
                    if digest(raw) != cached['sha256'] or cached['zip_crc'] != info.CRC:
                        raise ValueError('reused image changed')
                else:
                    raw = archive.read(info)
                if len(raw) != info.file_size:
                    raise ValueError('member size mismatch')
                shape = verify_image(raw)
                record = dict(sample_id=row['sample_id'], img_path=path.as_posix(),
                              sha256=digest(raw), bytes=len(raw), size=shape,
                              zip_crc=info.CRC, reused_canary=bool(cached))
                target = args.output / 'images' / path
                target.parent.mkdir(parents=True, exist_ok=True)
                # A crash between image publication and receipt is recovered only
                # after matching freshly verified source bytes; never overwrite.
                if target.exists():
                    if digest(target.read_bytes()) != record['sha256']:
                        raise ValueError('unreceipted image differs from source')
                else:
                    part = target.with_suffix('.jpeg.part')
                    if part.exists():
                        raise ValueError('partial file present; preserve and inspect before resuming')
                    with part.open('xb') as handle:
                        handle.write(raw)
                        handle.flush()
                    part.rename(target)
                with lock:
                    with progress.open('a', encoding='utf-8') as handle:
                        handle.write(json.dumps(record) + '\n')
                        handle.flush()
                    completed[row['sample_id']] = record
                    print(json.dumps(dict(completed=len(completed), total=len(rows), model=model)), flush=True)
        with (args.output / f'{model}-archive.json').open('a') as handle:
            handle.write(json.dumps(dict(etag=remote.etag, archive_bytes=remote.size,
                                         transferred_bytes=remote.transferred)) + '\n')

    with ThreadPoolExecutor(max_workers=6) as pool:
        list(pool.map(worker, plan['models']))
    receipt = dict(status='development_images_acquired', images=len(completed),
                   reserve_images_extracted=0, rating_inputs_read=False, **identity)
    with (args.output / 'receipt.json').open('x') as handle:
        json.dump(receipt, handle, indent=2)


if __name__ == '__main__':
    main()
