"""Freeze public model metadata and exact required download files, not weights."""
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import urllib.request

DEFINITIONS = {
    'sdxl': {'model': 'stabilityai/stable-diffusion-xl-base-1.0',
             'revision': '462165984030d82259a11f4367a4eed129e94a7b', 'pipeline': 'StableDiffusionXLPipeline',
             'dtype': 'float16', 'variant': 'fp16', 'width': 1024, 'height': 1024,
             'steps': 50, 'guidance_scale': 7.5, 'negative_prompt': '', 'offload': False},
    'qwen_image': {'model': 'Qwen/Qwen-Image', 'revision': '75e0b4be04f60ec59a75f475837eced720f823b6',
                   'pipeline': 'QwenImagePipeline', 'dtype': 'bfloat16', 'variant': None,
                   'width': 1328, 'height': 1328, 'steps': 50, 'true_cfg_scale': 4.0,
                   'negative_prompt': ' ', 'offload': True},
}


def select_file(name: str, key: str) -> bool:
    if name in {'model_index.json', 'README.md', 'LICENSE.md', 'LICENSE', 'LICENSE.txt'}:
        return True
    parts = name.split('/')
    if len(parts) != 2:
        return False
    component, base = parts
    if component not in {'tokenizer', 'tokenizer_2', 'text_encoder', 'text_encoder_2', 'unet', 'transformer', 'vae', 'scheduler'}:
        return False
    if base.endswith(('.json', '.txt', '.jinja', '.model')):
        return True
    if base.endswith('.safetensors'):
        return key != 'sdxl' or '.fp16.' in base
    return False


def freeze(output: Path):
    output.mkdir(parents=True, exist_ok=False)
    models = {}
    for key, definition in DEFINITIONS.items():
        url = f"https://huggingface.co/api/models/{definition['model']}/revision/{definition['revision']}?blobs=true"
        request = urllib.request.Request(url, headers={'User-Agent': 'ip-nz1-reproduction-freeze'})
        with urllib.request.urlopen(request, timeout=60) as response:
            metadata = json.load(response)
        if metadata['sha'] != definition['revision'] or metadata.get('gated'):
            raise ValueError('revision changed or gated model selected')
        files = []
        for row in metadata['siblings']:
            if select_file(row['rfilename'], key):
                item = {'path': row['rfilename'], 'size': row['size']}
                if row.get('lfs'):
                    item['sha256'] = row['lfs']['sha256']
                else:
                    item['git_blob_sha1'] = row['blobId']
                files.append(item)
        if not files or not any(r['path'].endswith('.safetensors') for r in files):
            raise ValueError('no weights selected')
        models[key] = {**definition, 'license': metadata.get('cardData', {}).get('license'),
                       'files': files, 'download_bytes': sum(r['size'] for r in files)}
        (output/(key+'-metadata.json')).write_text(json.dumps(metadata, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    result = {'schema_version': 1, 'purpose': 'independent_method_reproduction_pilot_not_original_numbers',
              'frozen_at_utc': datetime.now(timezone.utc).isoformat(),
              'panel_sha256': 'af8dec0dd82b84d56b98ddf02dc8f76aadedc48e43eeded45c6fe21d638dfe08',
              'seed_rule': '6910 + source_row_index_0based', 'rewriting': False, 'style_suffix': False,
              'models': models}
    (output/'generators.json').write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps({k: {'model': v['model'], 'revision': v['revision'], 'bytes': v['download_bytes'], 'files': len(v['files'])} for k, v in models.items()}))


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    freeze(parser.parse_args().output)
