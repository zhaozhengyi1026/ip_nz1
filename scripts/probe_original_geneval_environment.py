"""Freeze primary-source environment metadata; no installs, model weights or GPU.

Compare the actual color helper code before choosing a compatibility dependency.
All downloaded wheels here are small clip-benchmark source packages, not weights.
"""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
from urllib.parse import unquote, urlsplit
import urllib.request
import zipfile


def fetch(url):
    with urllib.request.urlopen(url, timeout=30) as response:
        return response.read()


def publish_bytes(path, data):
    with path.open('xb') as stream:
        stream.write(data)


def publish_json(path, value):
    publish_bytes(path, (json.dumps(value, indent=2, ensure_ascii=False)+'\n').encode())


def definitions(source, names):
    tree = ast.parse(source)
    found = {node.name: ast.dump(node, include_attributes=False) for node in tree.body
             if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name in names}
    if set(found) != set(names):
        raise ValueError('requested color helper definition missing')
    return found


def wheel_record(index_url, filename):
    import html
    import re
    matches = []
    for link in re.findall(r'href=[\"\']([^\"\']+)', fetch(index_url).decode()):
        link = html.unescape(link)
        if unquote(urlsplit(link).path.rsplit('/', 1)[-1]) == filename:
            if (urlsplit(link).scheme != 'https' or urlsplit(link).hostname not in {'download.pytorch.org','download-r2.pytorch.org'}
                    or not urlsplit(link).fragment.startswith('sha256=')):
                raise ValueError('wheel requires official host and content hash')
            checksum = urlsplit(link).fragment.split('=', 1)[1]
            if len(checksum) != 64 or any(c not in '0123456789abcdef' for c in checksum):
                raise ValueError('invalid wheel SHA256')
            matches.append({'filename': filename, 'url': link.split('#', 1)[0], 'sha256': checksum})
    if not matches or len({row['sha256'] for row in matches}) != 1:
        raise ValueError('no unique immutable wheel match for '+filename)
    return matches[0]


def probe(output):
    if not output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('project Temp output required')
    output.mkdir(parents=True, exist_ok=False)
    container_url = 'https://hub.docker.com/v2/repositories/pytorch/pytorch/tags/2.0.1-cuda11.7-cudnn8-runtime'
    raw = fetch(container_url)
    container = json.loads(raw)
    publish_bytes(output/'container-metadata.json', raw)
    candidates = [r for r in container['images'] if r['os']=='linux' and r['architecture']=='amd64']
    if len(candidates) != 1:
        raise ValueError('unique amd64 container required')
    sources = {}
    for version in ('1.4.0','1.6.2'):
        url = 'https://pypi.org/pypi/clip-benchmark/'+version+'/json'
        metadata = json.loads(fetch(url))
        publish_json(output/('clip-benchmark-'+version+'-metadata.json'), metadata)
        wheels = [r for r in metadata['urls'] if r['filename'].endswith('.whl')]
        if len(wheels) != 1 or wheels[0]['size'] > 5_000_000:
            raise ValueError('unexpected clip-benchmark package layout/size')
        wheel = wheels[0]
        body = fetch(wheel['url'])
        if hashlib.sha256(body).hexdigest() != wheel['digests']['sha256']:
            raise ValueError('package checksum mismatch')
        publish_bytes(output/wheel['filename'], body)
        with zipfile.ZipFile(io.BytesIO(body)) as archive:
            source = archive.read('clip_benchmark/metrics/zeroshot_classification.py')
        publish_bytes(output/('zeroshot_classification-'+version+'.py'), source)
        sources[version] = {'wheel_sha256':wheel['digests']['sha256'],
            'source_sha256':hashlib.sha256(source).hexdigest(), 'source':source,
            'requires_dist':metadata['info']['requires_dist']}
    names = ['zero_shot_classifier','run_classification']
    original, candidate = (definitions(sources[v]['source'], names) for v in ('1.4.0','1.6.2'))
    identical = {name:original[name]==candidate[name] for name in names}
    # Do not fetch multi-GB Torch wheels locally. Freeze their official URLs/hashes.
    torch_wheel = wheel_record('https://download.pytorch.org/whl/cu118/torch/',
                              'torch-2.0.1+cu118-cp310-cp310-linux_x86_64.whl')
    vision_wheel = wheel_record('https://download.pytorch.org/whl/cu118/torchvision/',
                               'torchvision-0.15.2+cu118-cp310-cp310-linux_x86_64.whl')
    result = {'schema_version':1, 'kind':'environment_source_probe_not_GPU_or_method_validation',
        'container':{'metadata_url':container_url,'tag':container['name'],'digest':candidates[0]['digest'],
                     'metadata_sha256':hashlib.sha256(raw).hexdigest()},
        'wheel_targets':{'torch':torch_wheel,'torchvision':vision_wheel},
        'clip_benchmark_versions':{v:{k:value for k,value in r.items() if k!='source'} for v,r in sources.items()},
        'color_helper_function_AST_identical':identical, 'all_compared_helpers_identical':all(identical.values()),
        'scope':'AST comparison is not transitive dependency, weight, kernel, or numerical runtime parity',
        'probe_source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    publish_json(output/'probe.json', result)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    result=probe(args.output)
    print(json.dumps({'kind':result['kind'],'container':result['container'],
                      'color_helpers_AST_identical':result['color_helper_function_AST_identical'],
                      'output':str(args.output)},ensure_ascii=False))
