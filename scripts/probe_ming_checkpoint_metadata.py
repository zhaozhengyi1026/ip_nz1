"""Inspect pinned small Ming configs without downloading weights or executing model code."""
import argparse
import hashlib
import json
from pathlib import Path
from urllib.request import urlopen

MODEL = 'inclusionAI/Ming-Image-0.1-Design'
REVISION = '208087ada1486931692c1896f38d4cd16ff3df82'


def validate_configs(transformer, vae):
    if transformer.get('alignment_padding_mode') != 'zero_masked' or transformer.get('multi_frame_output') is not False:
        raise ValueError('expected single-frame generation capability')
    if vae.get('_class_name') != 'AutoencoderKLQwenImage':
        raise ValueError('unsupported VAE class')
    channels = [vae[key] for key in ('input_channels','in_channels') if key in vae]
    if not channels or any(type(value) is not int or value != 4 for value in channels):
        raise ValueError('expected consistent four-channel VAE input')
    return dict(inference_profile='generation_edit',task='text-to-image',
                alignment_padding_mode='zero_masked',multi_frame_output=False,
                vae_input_channels=4,vae_sample_mode='argmax')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output',type=Path,required=True)
    args = parser.parse_args()
    if args.output.exists(): raise FileExistsError(args.output)
    configs, files = {}, {}
    for name in ('transformer/config.json','vae/config.json'):
        url = f'https://huggingface.co/{MODEL}/resolve/{REVISION}/{name}'
        with urlopen(url,timeout=30) as response: raw = response.read(1024*1024+1)
        if len(raw)>1024*1024: raise ValueError('configuration unexpectedly large')
        configs[name] = json.loads(raw)
        files[name] = dict(url=url,sha256=hashlib.sha256(raw).hexdigest(),bytes=len(raw),config=configs[name])
    capability = validate_configs(configs['transformer/config.json'],configs['vae/config.json'])
    receipt = dict(model=MODEL,revision=REVISION,files=files,capability=capability,
                   weights_downloaded=False,custom_model_code_executed=False,
                   runtime_compatibility_certified=False)
    with args.output.open('x',encoding='utf-8') as handle: json.dump(receipt,handle,indent=2)
    print(json.dumps(dict(capability=capability,total_config_bytes=sum(f['bytes'] for f in files.values()))))


if __name__ == '__main__': main()
