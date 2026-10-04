"""Extract prompt fields without decoding embedded ratings; response bytes contain labels."""
import argparse
import hashlib
import json
import urllib.request
from pathlib import Path

REVISION = 'e51e8a8070fadfbfe1f160436bf14e7664e87247'
URL = f'https://huggingface.co/datasets/BaiqiL/GenAI-Bench-1600/resolve/{REVISION}/genai_image.json'


def project(text):
    decoder = json.JSONDecoder()
    pos = 0
    def whitespace():
        nonlocal pos
        while pos < len(text) and text[pos].isspace():
            pos += 1
    def token(char):
        nonlocal pos
        whitespace()
        if pos >= len(text) or text[pos] != char:
            raise ValueError('unexpected JSON structure')
        pos += 1
    def string():
        nonlocal pos
        whitespace()
        if pos >= len(text) or text[pos] != '"':
            raise ValueError('expected JSON string')
        value, pos = decoder.raw_decode(text, pos)
        return value
    def skip():
        # Lexically skip a field, never convert its strings/numbers into values.
        nonlocal pos
        whitespace()
        start = pos
        stack = []
        quoted = escaped = False
        while pos < len(text):
            char = text[pos]
            if quoted:
                if escaped:
                    escaped = False
                elif char == '\\':
                    escaped = True
                elif char == '"':
                    quoted = False
            elif char == '"':
                quoted = True
            elif char in '[{':
                stack.append(char)
            elif char in ']}':
                if not stack:
                    break
                if stack.pop() != ('[' if char == ']' else '{'):
                    raise ValueError('unbalanced skipped field')
            elif char == ',' and not stack:
                break
            pos += 1
        if pos == start or quoted or stack:
            raise ValueError('incomplete skipped field')
    token('{')
    rows = []
    identities = set()
    while True:
        whitespace()
        if text[pos] == '}':
            pos += 1
            break
        identity = string()
        if identity in identities:
            raise ValueError('duplicate prompt index')
        identities.add(identity)
        token(':'); token('{')
        prompt = None
        keys = set()
        while True:
            whitespace()
            if text[pos] == '}':
                pos += 1
                break
            key = string()
            if key in keys:
                raise ValueError('duplicate field')
            keys.add(key)
            token(':')
            if key == 'prompt':
                prompt = string()
            else:
                skip()
            whitespace()
            if text[pos] == ',':
                pos += 1
            elif text[pos] != '}':
                raise ValueError('unexpected field delimiter')
        if not prompt:
            raise ValueError('missing prompt')
        rows.append(dict(prompt_group=identity, prompt=prompt))
        whitespace()
        if text[pos] == ',':
            pos += 1
        elif text[pos] != '}':
            raise ValueError('unexpected record delimiter')
    whitespace()
    if pos != len(text):
        raise ValueError('trailing data')
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    with urllib.request.urlopen(URL, timeout=60) as response:
        raw = response.read(4_000_001)
    if len(raw) > 4_000_000:
        raise ValueError('unexpected response size')
    rows = project(raw.decode('utf-8'))
    if len(rows) != 1600:
        raise ValueError('unexpected cohort size')
    report = dict(source_url=URL, revision=REVISION, raw_response_sha256=hashlib.sha256(raw).hexdigest(),
                  response_contains_rating_bytes=True, rating_values_decoded=False,
                  raw_response_saved=False, schema_validation_of_skipped_ratings=False,
                  source_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(), samples=rows)
    with args.output.open('x', encoding='utf-8') as handle:
        json.dump(report, handle, indent=2)
    print(json.dumps({k: v for k, v in report.items() if k != 'samples'} | {'prompts': len(rows)}))


if __name__ == '__main__':
    main()
