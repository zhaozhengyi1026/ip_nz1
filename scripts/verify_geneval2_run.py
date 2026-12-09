"""Offline consistency verification of a real scoring run (also supports v1 smoke).

Does not infer human correctness, claim AUROC, or substitute for upstream replay.
"""
import argparse
import hashlib
import json
import math
from pathlib import Path
import re


def hash_file(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False).encode()).hexdigest()


def compare_summary(actual, expected, path=()):
    """Exact structure/values except <=4 ULP for positive libm exp/log GM only.

    Observed Linux vs Windows libm delta was one ULP. Zero, AM, VQA, TIFA,
    identity and per-query probability masses remain exact; no generic epsilon.
    """
    if type(actual) is type(expected) and actual == expected:
        return []
    if isinstance(expected, dict):
        assert isinstance(actual, dict) and set(actual) == set(expected), f'summary mismatch: {path}'
        return [diff for key in expected for diff in compare_summary(actual[key], expected[key], path+(key,))]
    if isinstance(expected, list):
        assert isinstance(actual, list) and len(actual) == len(expected), f'summary mismatch: {path}'
        return [diff for i, value in enumerate(expected) for diff in compare_summary(actual[i], value, path+(i,))]
    allowed_gm = len(path) == 4 and path[0] == 'images' and path[2] in {'official', 'sensitivity_single_token'} and path[3] == 'gm'
    if (allowed_gm and type(actual) is float and type(expected) is float
            and math.isfinite(actual) and math.isfinite(expected) and actual > 0 and expected > 0):
        ulp = max(math.ulp(actual), math.ulp(expected))
        if abs(actual-expected) <= 4*ulp:
            return [{'path': list(path), 'recorded': actual, 'recomputed': expected,
                     'absolute_difference': abs(actual-expected), 'difference_in_ulps': abs(actual-expected)/ulp}]
    raise AssertionError(f'summary mismatch: {path}')


def verify(scoring: Path, images: Path, submitted_runner: Path, submitted_helper: Path,
           manifest_path: Path | None = None, image_root: Path | None = None,
           panel_path: Path | None = None) -> dict:
    if not __debug__:
        raise RuntimeError('verification must not run with Python optimization disabling assertions')
    run = json.loads((scoring/'run.json').read_text(encoding='utf-8'))
    config = run['config']
    assert digest(config) == run['fingerprint'], 'config digest'
    assert hash_file(submitted_runner) == config['runner_sha256'], 'submitted code hash'
    assert hash_file(submitted_helper) == config['helpers_sha256'], 'submitted helper hash'
    manifest_path = manifest_path if manifest_path is not None else images/'manifest.json'
    image_root = (image_root if image_root is not None else images).resolve()
    assert hash_file(manifest_path) == config['manifest_sha256'], 'manifest hash'
    manifest = json.loads(manifest_path.read_text(encoding='utf-8'))
    lookup = {r['sample_id']: r for r in manifest}
    assert len(lookup) == len(manifest) > 0, 'empty or duplicate manifest'
    assert [t['sample_id'] for t in config['tasks']] == [r['sample_id'] for r in manifest], 'manifest/task coverage or order'
    panel = None
    if panel_path is not None:
        assert config['model'] == 'Qwen/Qwen3-VL-8B-Instruct', 'frozen evaluator model'
        assert config['revision'] == '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b', 'frozen evaluator revision'
        assert config['upstream'] == 'a6e82d2289e8d418f27f0adee77908b07060eea3', 'frozen upstream commit'
        assert hash_file(panel_path) == config['panel_sha256'], 'panel hash'
        entries = json.loads(panel_path.read_text(encoding='utf-8'))
        panel = {r['prompt_id']: r for r in entries}
        assert len(panel) == len(entries), 'duplicate panel prompts'
        assert {t['prompt_id'] for t in config['tasks']} == set(panel), 'panel coverage'
    pairs = set()
    recomputed = []
    complete_queries = 0
    identity_records = 0
    inference_seconds = 0.0
    for task in config['tasks']:
        assert re.fullmatch(r'[A-Za-z0-9_-]+', task['sample_id']), 'unsafe sample ID'
        entry = lookup[task['sample_id']]
        assert entry['prompt_id'] == task['prompt_id'] and entry['generator'] == task['generator'], 'manifest identity'
        pair = (task['prompt_id'], task['generator'])
        assert pair not in pairs, 'duplicate prompt/generator'
        pairs.add(pair)
        relative = Path(entry['image_path'])
        image = (image_root/relative).resolve()
        assert not relative.is_absolute() and image.is_relative_to(image_root), 'unsafe image path'
        assert hash_file(image) == task['image_sha256'], 'image hash'
        if 'image_sha256' in entry:
            assert entry['image_sha256'] == task['image_sha256'], 'manifest image hash'
        assert task['queries'] and task['queries'][0]['query_id'] == 'holistic', 'holistic layout'
        if panel is not None:
            source = panel[task['prompt_id']]
            assert len(task['queries']) == len(source['vqa_list'])+1, 'query count'
            assert task['skills'] == source['skills'] and task['atom_count'] == source['atom_count'], 'panel metadata'
            holistic = ('Does this image show "{}"? Answer the question with Yes or No.'.format(source['prompt'])).format(source['prompt'])
            assert task['queries'][0]['text'] == holistic and task['queries'][0]['answer'] == 'Yes', 'holistic text'
            yes = ['Yes', 'yes', ' yes', ' Yes']
            assert task['queries'][0]['aliases'] == yes, 'holistic aliases'
            for i, ((text, answer), query) in enumerate(zip(source['vqa_list'], task['queries'][1:])):
                assert query['query_id'] == f'atom-{i:02d}', 'atom query order'
                assert query['text'] == text+' Answer in one word.' and query['answer'] == answer, 'panel question or target'
                aliases = yes
                if text.startswith('How many'):
                    digit = dict(zip('one two three four five six seven eight nine ten'.split(), map(str, range(1, 11)))).get(answer, 'other')
                    aliases = [answer, answer.capitalize(), ' '+answer, ' '+answer.capitalize(), digit, ' '+digit]
                assert query['aliases'] == aliases, 'panel aliases'
        values = []
        for query in task['queries']:
            path = scoring/(task['sample_id']+'--'+query['query_id']+'.json')
            row = json.loads(path.read_text(encoding='utf-8'))
            if panel is not None:
                assert 'identity' in row, 'production image identity required'
            assert row['fingerprint'] == run['fingerprint'] and row['query'] == query, 'query provenance'
            assert row['record_hash'] == digest({k: v for k, v in row.items() if k != 'record_hash'}), 'record digest'
            if 'identity' in row:
                assert row['identity'] == {k: task[k] for k in ('sample_id', 'prompt_id', 'generator', 'image_sha256')}, 'image identity'
                identity_records += 1
            masses = {int(k): v for k, v in row['token_masses'].items()}
            ids = row['token_ids']
            assert len(ids) == len(query['aliases']) and all(ids), 'alias token coverage'
            assert all(isinstance(p, (int, float)) and not isinstance(p, bool) and math.isfinite(p) and 0 <= p <= 1 for p in masses.values()), 'invalid probability'
            official = sum(masses[ts[0]] for ts in ids)
            single = sum(masses[t] for t in {ts[0] for ts in ids if len(ts) == 1})
            hard = int(row['prediction'].lower() in query['aliases'])
            normalized = int(row['prediction'].strip().casefold() in {s.strip().casefold() for s in query['aliases']})
            for key, value in [('official_soft', official), ('single_token_soft', single),
                               ('official_hard', hard), ('normalized_hard', normalized)]:
                assert row['scores'][key] == value, 'score mismatch'
            values.append(row['scores'])
            seconds = row['inference_seconds']
            assert isinstance(seconds, (int, float)) and not isinstance(seconds, bool) and math.isfinite(seconds) and seconds >= 0, 'invalid duration'
            inference_seconds += seconds
            complete_queries += 1
        def mean(xs):
            return sum(xs)/len(xs)
        def gm(xs):
            return 0.0 if 0 in xs else math.exp(mean([math.log(x) for x in xs]))
        atoms = values[1:]
        recomputed.append({'sample_id': task['sample_id'], 'prompt_id': task['prompt_id'], 'generator': task['generator'],
                           'official': {'vqascore': values[0]['official_soft'], 'tifa': mean([s['official_hard'] for s in atoms]),
                                        'am': mean([s['official_soft'] for s in atoms]), 'gm': gm([s['official_soft'] for s in atoms])},
                           'sensitivity_single_token': {'vqascore': values[0]['single_token_soft'],
                                                        'normalized_tifa': mean([s['normalized_hard'] for s in atoms]),
                                                        'am': mean([s['single_token_soft'] for s in atoms]),
                                                        'gm': gm([s['single_token_soft'] for s in atoms])}})
    summaries = list(scoring.glob('summary-*.json'))
    assert summaries, 'no completed summary'
    gm_roundoff = []
    exact_summaries = 0
    for path in summaries:
        summary = json.loads(path.read_text(encoding='utf-8'))
        expected = {'fingerprint': run['fingerprint'], 'images': recomputed}
        exact_summaries += int(summary == expected)
        gm_roundoff.extend({'summary_file': path.name, **row} for row in compare_summary(summary, expected))
    return {'kind': 'offline_consistency_not_human_alignment', 'passed': True,
            'fingerprint': run['fingerprint'], 'images': len(config['tasks']),
            'completed_queries': complete_queries, 'records_with_image_identity': identity_records,
            'manifest_sha256': hash_file(manifest_path), 'panel_checked': panel is not None,
            'panel_sha256': hash_file(panel_path) if panel_path is not None else None,
            'verifier_sha256': hash_file(Path(__file__)),
            'summaries_identical': exact_summaries, 'summaries_checked': len(summaries),
            'summary_comparison': 'exact_except_positive_GM_at_most_4ULP_cross_platform_libm',
            'gm_roundoff_differences': gm_roundoff, 'summed_query_inference_seconds': inference_seconds,
            'runtime': json.loads((scoring/'runtime.json').read_text(encoding='utf-8'))}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scoring', type=Path, required=True)
    parser.add_argument('--images', type=Path, required=True)
    parser.add_argument('--submitted-runner', type=Path, required=True)
    parser.add_argument('--submitted-helper', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--manifest', type=Path, help='explicit production manifest, e.g. generation/manifest-64.json')
    parser.add_argument('--image-root', type=Path, help='explicit production root, e.g. generation/samples')
    parser.add_argument('--panel', type=Path, help='also validate frozen question/target/prompt coverage')
    args = parser.parse_args()
    result = verify(args.scoring, args.images, args.submitted_runner, args.submitted_helper,
                    args.manifest, args.image_root, args.panel)
    # Receipt is generated evidence, never overwrite an earlier verification.
    with args.output.open('x', encoding='utf-8') as stream:
        json.dump(result, stream, ensure_ascii=False, indent=2)
        stream.write('\n')
    print(json.dumps(result, ensure_ascii=False))


if __name__ == '__main__':
    main()
