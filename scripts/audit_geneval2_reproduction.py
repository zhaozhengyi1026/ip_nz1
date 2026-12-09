"""CPU-only GenEval2 data/tokenizer audit; never import upstream evaluation.py."""
from __future__ import annotations

import argparse
import ast
from collections import Counter
import hashlib
import json
from pathlib import Path
import platform
import urllib.request

UPSTREAM_COMMIT = 'a6e82d2289e8d418f27f0adee77908b07060eea3'
MODEL_REVISION = '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'
YES = ['Yes', 'yes', ' yes', ' Yes']
NUMBERS = dict(zip('one two three four five six seven eight nine ten'.split(), map(str, range(1, 11))))


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def normalized_text(data: bytes) -> str:
    return data.decode('utf-8-sig').replace('\r\n', '\n')


def answers(question: str, answer: str) -> list[str]:
    if question.startswith('How many'):
        digit = NUMBERS.get(answer, 'other')
        return [answer, answer.capitalize(), ' '+answer, ' '+answer.capitalize(), digit, ' '+digit]
    return YES.copy()


def inspect_data(rows: list[dict]) -> dict:
    if len({r['prompt'] for r in rows}) != len(rows):
        raise ValueError('duplicate prompts')
    for row in rows:
        if not row['vqa_list'] or len(row['vqa_list']) != len(row['skills']):
            raise ValueError('question/skill mismatch')
        if not 3 <= row['atom_count'] <= 10:
            raise ValueError('unexpected atomicity')
    return {
        'prompts': len(rows),
        'atomicity_counts': dict(sorted(Counter(r['atom_count'] for r in rows).items())),
        'question_count': sum(len(r['vqa_list']) for r in rows),
        'skills': dict(Counter(s for r in rows for s in r['skills'])),
        'question_minus_atom_count': dict(sorted(Counter(len(r['vqa_list'])-r['atom_count'] for r in rows).items())),
        'count_answers': dict(Counter(a for r in rows for q, a in r['vqa_list'] if q.startswith('How many'))),
    }


def select_panel(rows: list[dict], per_level: int = 8) -> list[dict]:
    """Deterministic prompt-only sample; original row indices remain explicit."""
    if not 1 <= per_level <= 100:
        raise ValueError('per_level must be 1..100')
    selected = []
    for level in range(3, 11):
        group = [(i, r) for i, r in enumerate(rows) if r['atom_count'] == level]
        if len(group) < per_level:
            raise ValueError('not enough prompts')
        group.sort(key=lambda item: sha256(('geneval2-pilot-20261019-v1\n'+item[1]['prompt']).encode()))
        for index, row in group[:per_level]:
            selected.append({'source_row_index_0based': index, 'prompt_id': f'ge2-{index:04d}', **row})
    return selected


def selected_upstream_functions(source: str, names: set[str]) -> dict:
    """Only compile named, inspected pure/control functions, with no module imports."""
    tree = ast.parse(source)
    functions = [n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in names]
    if {n.name for n in functions} != names:
        raise ValueError('upstream functions changed')
    scope = {}
    exec(compile(ast.Module(body=functions, type_ignores=[]), '<audited-upstream-functions>', 'exec'), scope)
    return scope


def synthetic_checks(source: str) -> dict:
    scope = selected_upstream_functions(source, {'return_numeric_string', 'tifa', 'vqa_score'})
    scope['send_message_with_image'] = lambda *a, **k: ('Yes', 0.8)
    # Official pred.lower() does not normalize the candidate list.
    normal = scope['tifa']([['Is it red?', 'Yes']], 'synthetic-unused')[0]
    scope['send_message_with_image'] = lambda *a, **k: (' YES', 0.8)
    leading = scope['tifa']([['Is it red?', 'Yes']], 'synthetic-unused')[0]
    try:
        scope['vqa_score']('a {red} cat', 'synthetic-unused')
        brace_error = None
    except (KeyError, ValueError) as exc:
        brace_error = type(exc).__name__
    return {'synthetic_not_model_inference': True, 'hard_tifa_Yes': normal,
            'hard_tifa_leading_uppercase_Yes': leading,
            'vqascore_braces_second_format_error': brace_error}


def fetch(url: str) -> bytes:
    request = urllib.request.Request(url, headers={'User-Agent': 'ip-nz1-reproduction-audit'})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--upstream', type=Path, default=Path('external/GenEval2'))
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    # Fail rather than overwrite an earlier receipt.
    args.output.mkdir(parents=True, exist_ok=False)
    files = {}
    for name in ('README.md', 'evaluation.py', 'soft_tifa_analysis.py', 'geneval2_data.jsonl', 'LICENSE'):
        data = (args.upstream/name).read_bytes()
        remote = fetch(f'https://raw.githubusercontent.com/facebookresearch/GenEval2/{UPSTREAM_COMMIT}/{name}')
        (args.output/name).write_bytes(remote)
        files[name] = {'local_sha256': sha256(data), 'upstream_sha256': sha256(remote),
                       'byte_identical': data == remote, 'text_identical_after_newline_bom_normalization': normalized_text(data) == normalized_text(remote)}
        if normalized_text(data) != normalized_text(remote):
            raise ValueError(f'local/upstream drift in {name}')
    rows = [json.loads(line) for line in (args.upstream/'geneval2_data.jsonl').read_text(encoding='utf-8').splitlines() if line.strip()]
    from tokenizers import Tokenizer
    tokenizer_bytes = fetch(f'https://huggingface.co/Qwen/Qwen3-VL-8B-Instruct/resolve/{MODEL_REVISION}/tokenizer.json')
    (args.output/'tokenizer.json').write_bytes(tokenizer_bytes)
    tokenizer = Tokenizer.from_str(tokenizer_bytes.decode())
    candidates = sorted({(q, a) for r in rows for q, a in r['vqa_list']})
    token_rows = []
    for question, answer in candidates:
        variants = answers(question, answer)
        ids = [tokenizer.encode(s, add_special_tokens=False).ids for s in variants]
        first = [x[0] for x in ids]
        token_rows.append({'question': question, 'answer': answer, 'variants': variants,
                           'token_ids': ids, 'duplicate_first_tokens': len(first)-len(set(first)),
                           'all_single_token': all(len(x) == 1 for x in ids)})
    panel = select_panel(rows)
    for name, value in [('token_audit.json', token_rows), ('pilot_panel.json', panel)]:
        (args.output/name).write_text(json.dumps(value, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    report = {'schema_version': 1, 'kind': 'CPU data and tokenizer audit; not experimental findings',
              'upstream_commit': UPSTREAM_COMMIT, 'model_revision': MODEL_REVISION,
              'python': platform.python_version(), 'files': files, 'data': inspect_data(rows),
              'tokenizer_sha256': sha256(tokenizer_bytes),
              'unique_question_answer_pairs': len(token_rows),
              'pairs_with_duplicate_first_tokens': sum(r['duplicate_first_tokens'] > 0 for r in token_rows),
              'pairs_with_multitoken_variants': sum(not r['all_single_token'] for r in token_rows),
              'synthetic_checks': synthetic_checks((args.upstream/'evaluation.py').read_text(encoding='utf-8')),
              'pilot_prompts': len(panel), 'pilot_images_planned': 2*len(panel),
              'pilot_panel_sha256': sha256((args.output/'pilot_panel.json').read_bytes())}
    (args.output/'audit.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
