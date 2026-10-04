"""Fetch only fixed development ZIP members over checked HTTP byte ranges."""
import argparse
import csv
import hashlib
import io
import json
import urllib.request
import zipfile
from pathlib import Path
from PIL import Image

REVISION = 'e51e8a8070fadfbfe1f160436bf14e7664e87247'


class RangeFile(io.RawIOBase):
    def __init__(self, url):
        super().__init__()
        self.url, self.position, self.transferred = url, 0, 0
        with urllib.request.urlopen(urllib.request.Request(url, method='HEAD'), timeout=30) as response:
            self.size = int(response.headers['Content-Length'])
            self.etag = response.headers['ETag']
        if self.size <= 0:
            raise ValueError('invalid archive size')
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.position
    def seek(self, offset, whence=0):
        position = offset if whence == 0 else self.position + offset if whence == 1 else self.size + offset
        if position < 0:
            raise ValueError('negative seek')
        self.position = position
        return position
    def read(self, size=-1):
        count = self.size-self.position if size < 0 else min(size, self.size-self.position)
        if count <= 0: return b''
        if count > 16_000_000:
            raise ValueError('refusing unexpectedly large range')
        first, last = self.position, self.position+count-1
        request = urllib.request.Request(self.url, headers={'Range':f'bytes={first}-{last}', 'If-Range':self.etag})
        with urllib.request.urlopen(request, timeout=30) as response:
            if response.status != 206 or response.headers.get('Content-Range') != f'bytes {first}-{last}/{self.size}':
                raise ValueError('server did not honor exact byte range')
            if response.headers.get('ETag') != self.etag:
                raise ValueError('archive changed during acquisition')
            raw = response.read(count+1)
        if len(raw) != count: raise ValueError('truncated/oversized range')
        self.position += count
        self.transferred += count
        return raw


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest',type=Path,required=True)
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    plan_path = Path('research/artifacts/genai_development_input_plan_2026-10-04.json')
    plan = json.loads(plan_path.read_text(encoding='utf-8'))
    if hashlib.sha256(args.manifest.read_bytes()).hexdigest() != plan['manifest_sha256']:
        raise ValueError('development manifest changed')
    with args.manifest.open(encoding='utf-8', newline='') as handle:
        rows = [r for r in csv.DictReader(handle) if r['canary'] == '1']
    if len(rows) != 24 or any(r['experiment_pool'] != 'development' for r in rows):
        raise ValueError('fixed 24 development images required')
    args.output.mkdir(parents=True,exist_ok=False)
    completed = []
    archives = []
    # Progress receipts survive a subsequent archive/network failure.
    for model in plan['models']:
        url = f'https://huggingface.co/datasets/BaiqiL/GenAI-Bench-1600/resolve/{REVISION}/{model}.zip'
        remote = RangeFile(url)
        with zipfile.ZipFile(remote) as archive:
            names = archive.namelist()
            if len(names) != len(set(names)):
                raise ValueError('duplicate ZIP member')
            for row in (r for r in rows if r['generator'] == model):
                path = Path(row['img_path'])
                if path.is_absolute() or '..' in path.parts:
                    raise ValueError('unsafe member path')
                info = archive.getinfo(path.as_posix())
                if info.file_size > 16_000_000 or info.is_dir():
                    raise ValueError('invalid image member')
                raw = archive.read(info)  # zipfile verifies member CRC.
                with Image.open(io.BytesIO(raw)) as image:
                    image.verify()
                with Image.open(io.BytesIO(raw)) as image:
                    image.load()
                    shape, image_format = image.size, image.format
                target = args.output / 'images' / path
                target.parent.mkdir(parents=True,exist_ok=True)
                with target.open('xb') as handle: handle.write(raw)
                completed.append(dict(sample_id=row['sample_id'],img_path=path.as_posix(),
                                      sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),
                                      size=shape,format=image_format,zip_crc=info.CRC))
                with (args.output/'progress.jsonl').open('a',encoding='utf-8') as handle:
                    handle.write(json.dumps(completed[-1])+'\n')
                print(json.dumps({'completed':len(completed),'model':model,'sample_id':row['sample_id']}),flush=True)
        archives.append(dict(model=model,url=url,etag=remote.etag,archive_bytes=remote.size,
                             transferred_bytes=remote.transferred,whole_archive_sha256_measured=False))
    receipt = dict(status='24_development_canary_images_acquired',revision=REVISION,images=completed,
                   archives=archives,human_rating_values_read=False,reserve_images_extracted=0,
                   old_source_image_duplicates_checked=False,redistribution_rights_certified=False,
                   manifest_sha256=plan['manifest_sha256'],
                   source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
    with (args.output/'receipt.json').open('x',encoding='utf-8',newline='\n') as handle:
        json.dump(receipt,handle,indent=2)


if __name__ == '__main__':
    main()
