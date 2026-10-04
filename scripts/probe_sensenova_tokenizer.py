"""Pinned native tokenizer/conversation probe; no weights or model instantiation."""
import argparse
import hashlib
import json
import sys
from pathlib import Path

from sensenova_native_prompt import render


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    freeze_path = Path('research/artifacts/sensenova_inference_source_2026-10-04.json')
    freeze = json.loads(freeze_path.read_text(encoding='utf-8'))
    actual = {p.relative_to(args.source).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
              for p in (args.source / 'sensenova_u1').rglob('*.py')}
    if actual != freeze['files_sha256']:
        raise ValueError('native source SHA mismatch')
    args.output.mkdir(parents=True, exist_ok=False)
    receipt = dict(model=freeze['model'], revision=freeze['revision'],
                   source_freeze_sha256=hashlib.sha256(freeze_path.read_bytes()).hexdigest(),
                   script_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                   helper_sha256=hashlib.sha256(Path('scripts/sensenova_native_prompt.py').read_bytes()).hexdigest(),
                   human_labels_read=False, weights_downloaded=False, model_instantiated=False)
    (args.output / 'receipt.json').write_text(json.dumps(receipt, indent=2), encoding='utf-8')
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer
    import torch
    def blocked(*args, **kwargs):
        raise RuntimeError('weight IO forbidden in tokenizer probe')
    torch.load = blocked
    torch.save = blocked
    tokenizer_files = ['added_tokens.json', 'merges.txt', 'special_tokens_map.json',
                       'tokenizer_config.json', 'vocab.json']
    snapshot = snapshot_download(repo_id=freeze['model'], revision=freeze['revision'],
                                 allow_patterns=tokenizer_files)
    if any(not (Path(snapshot) / name).is_file() for name in tokenizer_files):
        raise ValueError('incomplete pinned tokenizer files; refuse fallback tokenizer')
    tokenizer = AutoTokenizer.from_pretrained(snapshot, trust_remote_code=False, local_files_only=True)
    expected = {'<IMG_CONTEXT>': 151669, '<img>': 151670, '</img>': 151671, '<|im_end|>': 151645}
    observed = {token: tokenizer.encode(token, add_special_tokens=False) for token in expected}
    diagnostics = dict(tokenizer_class=type(tokenizer).__name__, expected_special_tokens=expected,
                       actual_special_tokens=observed)
    (args.output / 'token_diagnostics.json').write_text(json.dumps(diagnostics, indent=2), encoding='utf-8')
    for token, identity in expected.items():
        if observed[token] != [identity]:
            raise ValueError(f'native special-token encoding mismatch: {token}; observed={observed[token]}; class={type(tokenizer).__name__}')
    sys.path.insert(0, str(args.source.resolve()))
    from sensenova_u1.models.neo_unify.conversation import get_conv_template
    question = 'Does this image accurately match the following description? Answer only Yes or No. Description: A red cube.'
    checks = []
    for grid in ((16, 16), (32, 32)):
        rendered = render(get_conv_template('neo1_0'), question, [grid], .5)
        template = get_conv_template('neo1_0')
        template.system_message = ''
        template.append_message(template.roles[0], '<image>\n' + question)
        template.append_message(template.roles[1], None)
        count = int(grid[0] * grid[1] * .5 ** 2)
        native = template.get_prompt().replace('<image>', '<img>' + '<IMG_CONTEXT>' * count + '</img>', 1)
        if rendered['query'] != native or rendered['eos_separator'] != '<|im_end|>':
            raise ValueError('native chat-format mismatch')
        ids = tokenizer.encode(native, add_special_tokens=False)
        if ids.count(151669) != count or ids.count(151670) != 1 or ids.count(151671) != 1:
            raise ValueError('encoded image placeholder count mismatch')
        checks.append(dict(grid=list(grid), image_context_tokens=count, input_tokens=len(ids),
                           query_sha256=hashlib.sha256(native.encode()).hexdigest()))
    binary = {}
    for answer in ('Yes', 'No'):
        variants = {answer, ' ' + answer, answer.lower(), ' ' + answer.lower()}
        encoded = {text: tokenizer.encode(text, add_special_tokens=False) for text in sorted(variants)}
        if any(len(ids) != 1 for ids in encoded.values()):
            raise ValueError('binary candidate not single-token; do not silently use its first subtoken')
        binary[answer] = dict(encodings=encoded, token_ids=sorted({ids[0] for ids in encoded.values()}))
    if set(binary['Yes']['token_ids']) & set(binary['No']['token_ids']):
        raise ValueError('binary token sets overlap')
    report = dict(native_format_checks=checks, binary_candidates=binary,
                  tokenizer_class=type(tokenizer).__name__, weights_downloaded=False,
                  model_instantiated=False, understanding_generation_verified=False,
                  tokenizer_files_sha256={name: hashlib.sha256((Path(snapshot) / name).read_bytes()).hexdigest()
                                          for name in tokenizer_files})
    (args.output / 'probe.json').write_text(json.dumps(report, indent=2), encoding='utf-8')
    print(json.dumps(report), flush=True)


if __name__ == '__main__':
    main()
