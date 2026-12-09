"""CPU-only human alignment analysis with blinded identities and prompt bootstrap.

Requires actual review exports; synthetic input is rejected unless explicitly
enabled, and never reported as an experimental result. No GPU/model imports.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from itertools import combinations
import json
import math
from pathlib import Path
import random

try:
    from .run_geneval2_scores import MODEL, MODEL_REVISION, aggregate, digest, file_hash, publish, read_checkpoint
    from .audit_geneval2_reproduction import answers as expected_aliases
except ImportError:
    from run_geneval2_scores import MODEL, MODEL_REVISION, aggregate, digest, file_hash, publish, read_checkpoint
    from audit_geneval2_reproduction import answers as expected_aliases

METHODS = ('vqascore', 'tifa', 'soft_tifa_am', 'soft_tifa_gm')
CONTRASTS = (('soft_tifa_gm', 'vqascore'), ('soft_tifa_gm', 'tifa'), ('soft_tifa_gm', 'soft_tifa_am'))
ANSWERS = {'yes', 'no', 'uncertain'}


def auc(labels: list[int], scores: list[float]) -> float | None:
    if len(labels) != len(scores) or any(type(y) is not int or y not in (0, 1) for y in labels):
        raise ValueError('binary integer labels and aligned scores required')
    if any(isinstance(s, bool) or not isinstance(s, (int, float)) or not math.isfinite(s) for s in scores):
        raise ValueError('finite numeric scores required')
    positives = sum(labels)
    negatives = len(labels)-positives
    if not positives or not negatives:
        return None
    groups = defaultdict(lambda: [0, 0])
    for label, score in zip(labels, scores):
        groups[score][label] += 1
    wins = 0.0
    negative_before = 0
    for score in sorted(groups):
        neg, pos = groups[score]
        wins += pos*(negative_before+neg/2)
        negative_before += neg
    return wins/(positives*negatives)


def percentile(values: list[float], q: float) -> float:
    ordered = sorted(values)
    if not ordered or not 0 <= q <= 1:
        raise ValueError('invalid quantile input')
    location = (len(ordered)-1)*q
    low = math.floor(location)
    high = math.ceil(location)
    return ordered[low]+(ordered[high]-ordered[low])*(location-low)


def cluster_bootstrap(rows: list[dict], resamples=2000, seed=6910, min_valid=200) -> dict:
    if resamples < 1 or not 1 <= min_valid <= resamples:
        raise ValueError('invalid bootstrap budget')
    groups = defaultdict(list)
    for row in rows:
        groups[row['prompt_id']].append(row)
    keys = sorted(groups)
    draws = {f'{a}_minus_{b}': [] for a, b in CONTRASTS}
    valid = invalid = 0
    rng = random.Random(seed)
    for _ in range(resamples if keys else 0):
        # Every selected prompt brings all of its generator images, with multiplicity.
        sample = [row for key in rng.choices(keys, k=len(keys)) for row in groups[key]]
        labels = [r['label'] for r in sample]
        metrics = {name: auc(labels, [r['scores'][name] for r in sample]) for name in METHODS}
        if metrics['vqascore'] is None:
            invalid += 1
            continue
        valid += 1
        for a, b in CONTRASTS:
            draws[f'{a}_minus_{b}'].append(metrics[a]-metrics[b])
    status = 'estimated' if valid >= min_valid else 'insufficient_valid_replicates'
    return {'unit': 'prompt_cluster_all_generators_together', 'resamples_requested': resamples,
            'replicates_attempted': valid+invalid,
            'seed': seed, 'valid_replicates': valid, 'single_class_replicates': invalid,
            'status': status, 'intervals_95_percentile': {
                name: [percentile(values, .025), percentile(values, .975)] if status == 'estimated' else None
                for name, values in draws.items()},
            'exploratory': True, 'multiplicity_adjusted': False}


def consensus(votes: list[list[str]], atom_count: int) -> dict:
    if atom_count < 1 or not votes or any(len(row) != atom_count or any(v not in ANSWERS for v in row) for row in votes):
        raise ValueError('complete, aligned atom answers required')
    atoms = []
    for answers in zip(*votes):
        atoms.append(1 if all(v == 'yes' for v in answers) else 0 if all(v == 'no' for v in answers) else None)
    # Conservative primary: every condition must have unanimous definite answers.
    primary = int(all(atoms)) if all(a is not None for a in atoms) else None
    # Separate sensitivity: any definitely failed condition implies whole-prompt failure.
    logical = 0 if 0 in atoms else 1 if all(a == 1 for a in atoms) else None
    return {'atoms': atoms, 'primary': primary, 'logical_all_sensitivity': logical,
            'unresolved_atoms': sum(a is None for a in atoms)}


def agreement(left: list[str], right: list[str]) -> dict:
    if len(left) != len(right) or any(v not in ANSWERS for v in left+right):
        raise ValueError('invalid agreement answers')
    pairs = [(a, b) for a, b in zip(left, right) if 'uncertain' not in (a, b)]
    if not pairs:
        return {'definite_pairs': 0, 'agreement': None, 'cohen_kappa': None}
    n = len(pairs)
    observed = sum(a == b for a, b in pairs)/n
    p_left = sum(a == 'yes' for a, _ in pairs)/n
    p_right = sum(b == 'yes' for _, b in pairs)/n
    expected = p_left*p_right+(1-p_left)*(1-p_right)
    return {'definite_pairs': n, 'agreement': observed,
            'cohen_kappa': None if expected == 1 else (observed-expected)/(1-expected)}


def load_scores(directories: list[Path]) -> dict:
    result = {}
    signatures = set()
    pairs = set()
    for directory in directories:
        run = json.loads((directory/'run.json').read_text(encoding='utf-8'))
        config = run['config']
        if digest(config) != run['fingerprint']:
            raise ValueError('machine run fingerprint mismatch')
        if config['model'] != MODEL or config['revision'] != MODEL_REVISION:
            raise ValueError('this pilot requires the frozen official Qwen3-VL evaluator')
        signatures.add((config['runner_sha256'], config['helpers_sha256']))
        for task in config['tasks']:
            if task['sample_id'] in result:
                raise ValueError('duplicate machine sample across runs')
            pair = (task['prompt_id'], task['generator'])
            if pair in pairs:
                raise ValueError('duplicate prompt/generator across scoring runs')
            pairs.add(pair)
            identity = {k: task[k] for k in ('sample_id', 'prompt_id', 'generator', 'image_sha256')}
            calls = []
            for query in task['queries']:
                record = read_checkpoint(directory/(task['sample_id']+'--'+query['query_id']+'.json'), run['fingerprint'], query, identity)
                if record is None:
                    raise ValueError('machine scoring is incomplete; do not fill missing questions with zero')
                calls.append(record)
            if len(calls) < 2 or task['queries'][0]['query_id'] != 'holistic':
                raise ValueError('unexpected machine question layout')
            soft = [r['scores']['official_soft'] for r in calls[1:]]
            aggregated = aggregate(soft)
            single_aggregated = aggregate([r['scores']['single_token_soft'] for r in calls[1:]])
            result[task['sample_id']] = {**identity, 'skills': task['skills'], 'soft_atoms': soft,
                                       'panel_sha256': config['panel_sha256'], 'queries': task['queries'][1:],
                                       'evidence_sha256': digest({'run_fingerprint': run['fingerprint'], 'record_hashes': [r['record_hash'] for r in calls]}),
                                       'hard_atoms': [r['scores']['official_hard'] for r in calls[1:]],
                                       'single_token_scores': {'vqascore': calls[0]['scores']['single_token_soft'],
                                                               'tifa': sum(r['scores']['official_hard'] for r in calls[1:])/len(soft),
                                                               'soft_tifa_am': single_aggregated['am'], 'soft_tifa_gm': single_aggregated['gm']},
                                       'scores': {'vqascore': calls[0]['scores']['official_soft'],
                                                  'tifa': sum(r['scores']['official_hard'] for r in calls[1:])/len(soft),
                                                  'soft_tifa_am': aggregated['am'], 'soft_tifa_gm': aggregated['gm']}}
    if len(signatures) != 1:
        raise ValueError('machine runs use different scoring implementations')
    return result


def load_reviews(paths: list[Path], identity_path: Path, panel_path: Path, machine: dict, allow_synthetic=False) -> tuple:
    identities = json.loads(identity_path.read_text(encoding='utf-8'))
    if identities.get('schema_version') != 1 or identities['panel_sha256'] != file_hash(panel_path):
        raise ValueError('review identity/panel version mismatch')
    panel = {r['prompt_id']: r for r in json.loads(panel_path.read_text(encoding='utf-8'))}
    by_item = {}
    samples = set()
    for item in identities['items']:
        if item['item_id'] in by_item or item['sample_id'] in samples:
            raise ValueError('duplicate blinded item or sample identity')
        source = machine.get(item['sample_id'])
        if source is None or any(item[k] != source[k] for k in ('prompt_id', 'image_sha256')):
            raise ValueError('review image identity does not match machine scoring')
        if item['prompt_id'] not in panel or len(panel[item['prompt_id']]['vqa_list']) != len(source['soft_atoms']):
            raise ValueError('review questions do not match frozen panel')
        if source['panel_sha256'] != file_hash(panel_path):
            raise ValueError('machine scoring used a different panel')
        for (question, answer), query in zip(panel[item['prompt_id']]['vqa_list'], source['queries']):
            if query['text'] != question+' Answer in one word.' or query['aliases'] != expected_aliases(question, answer):
                raise ValueError('machine questions differ from review conditions')
        by_item[item['item_id']] = item
        samples.add(item['sample_id'])
    if samples != set(machine):
        raise ValueError('identity map must cover the entire scored pool')
    reviews = {}
    origins = set()
    for path in paths:
        export = json.loads(path.read_text(encoding='utf-8'))
        origin = export.get('data_origin')
        if origin != 'human_review' and not (allow_synthetic and origin == 'synthetic_test'):
            raise ValueError('human review required; synthetic input needs explicit test mode')
        origins.add(origin)
        if (export.get('schema_version') != 1 or export.get('blind') is not True
                or export.get('review_set_sha256') != file_hash(identity_path)):
            raise ValueError('blinding or review-set provenance missing')
        reviewer = export['reviewer_id']
        if not isinstance(reviewer, str) or not reviewer.strip() or reviewer in reviews:
            raise ValueError('anonymous reviewer IDs must be nonempty and unique')
        answers = {}
        for row in export['reviews']:
            item = by_item.get(row['item_id'])
            if item is None or row['item_id'] in answers:
                raise ValueError('unknown or duplicate reviewed item')
            if row['image_sha256'] != item['image_sha256'] or row.get('judgment_locked') is not True:
                raise ValueError('review image mismatch or incomplete judgment')
            expected = len(panel[item['prompt_id']]['vqa_list'])
            if (len(row['atom_answers']) != expected or any(a not in ANSWERS for a in row['atom_answers'])
                    or row['holistic_answer'] not in ANSWERS):
                raise ValueError('review answer count/value mismatch')
            answers[row['item_id']] = row
        reviews[reviewer] = answers
    if not reviews:
        raise ValueError('no human review exports')
    if len(origins) != 1:
        raise ValueError('human and synthetic review input must not be mixed')
    return by_item, reviews, next(iter(origins))


def describe(rows, resamples, seed, min_valid):
    labels = [r['label'] for r in rows]
    points = {name: auc(labels, [r['scores'][name] for r in rows]) for name in METHODS}
    return {'images': len(rows), 'prompts': len({r['prompt_id'] for r in rows}), 'positives': sum(labels),
            'negatives': len(labels)-sum(labels), 'auroc': points,
            'differences': {f'{a}_minus_{b}': None if points[a] is None else points[a]-points[b] for a, b in CONTRASTS},
            'bootstrap': cluster_bootstrap(rows, resamples, seed, min_valid)}


def analyze(machine: dict, items: dict, reviews: dict, resamples=2000, seed=6910, min_valid=200,
            allow_single=False, allow_incomplete=False):
    if len(reviews) < 2 and not allow_single:
        raise ValueError('at least two reviewers required; single-reviewer exploration must be explicit')
    names = sorted(reviews)
    coverage = {name: {'reviewed': len(rows), 'missing': len(items)-len(rows)} for name, rows in reviews.items()}
    if any(row['missing'] for row in coverage.values()) and not allow_incomplete:
        raise ValueError('incomplete review coverage; explicit exploratory override required')
    primary, sensitivity, single_token = [], [], []
    unresolved = 0
    pair_answers = {pair: ([], []) for pair in combinations(names, 2)}
    skills = defaultdict(lambda: {'conditions': 0, 'human_yes': 0, 'soft_sum': 0., 'hard_errors': 0})
    model_coverage = {model: {'scored_images': sum(r['generator'] == model for r in machine.values()),
                              'reviewed_by_all': 0, 'primary_eligible': 0, 'unresolved': 0}
                      for model in {r['generator'] for r in machine.values()}}
    whole_atom_comparison = Counter()
    for item_id, item in items.items():
        if not all(item_id in reviews[name] for name in names):
            continue
        source = machine[item['sample_id']]
        model_coverage[source['generator']]['reviewed_by_all'] += 1
        votes = [reviews[name][item_id]['atom_answers'] for name in names]
        truth = consensus(votes, len(source['soft_atoms']))
        whole_votes = [reviews[name][item_id]['holistic_answer'] for name in names]
        whole = 1 if all(v == 'yes' for v in whole_votes) else 0 if all(v == 'no' for v in whole_votes) else None
        if whole is None or truth['primary'] is None:
            whole_atom_comparison['not_jointly_definite'] += 1
        else:
            whole_atom_comparison['agree' if whole == truth['primary'] else 'disagree'] += 1
        base = {'prompt_id': source['prompt_id'], 'generator': source['generator'], 'scores': source['scores']}
        if truth['primary'] is not None:
            primary.append({**base, 'label': truth['primary']})
            single_token.append({**base, 'label': truth['primary'], 'scores': source['single_token_scores']})
            model_coverage[source['generator']]['primary_eligible'] += 1
        else:
            unresolved += 1
            model_coverage[source['generator']]['unresolved'] += 1
        if truth['logical_all_sensitivity'] is not None:
            sensitivity.append({**base, 'label': truth['logical_all_sensitivity']})
        for pair, (left, right) in pair_answers.items():
            left.extend(reviews[pair[0]][item_id]['atom_answers'])
            right.extend(reviews[pair[1]][item_id]['atom_answers'])
        for i, label in enumerate(truth['atoms']):
            if label is None:
                continue
            row = skills[source['skills'][i]]
            row['conditions'] += 1
            row['human_yes'] += label
            row['soft_sum'] += source['soft_atoms'][i]
            row['hard_errors'] += source['hard_atoms'][i] != label
    models = sorted({r['generator'] for r in machine.values()})
    individual = {}
    for name in names:
        rows = []
        for item_id, review in reviews[name].items():
            source = machine[items[item_id]['sample_id']]
            truth = consensus([review['atom_answers']], len(source['soft_atoms']))
            if truth['primary'] is not None:
                rows.append({'label': truth['primary'], 'scores': source['scores']})
        individual[name] = {'eligible_images': len(rows),
                            'auroc': {method: auc([r['label'] for r in rows], [r['scores'][method] for r in rows]) for method in METHODS}}
    return {'cohort': 'unanimous_definite_on_every_condition', 'reviewer_count': len(names),
            'single_reviewer_exploratory': len(names) == 1, 'identity_does_not_prove_reviewers_are_independent_people': True,
            'coverage': coverage, 'reference_coverage_by_generator': model_coverage,
            'images_excluded_for_disagreement_or_uncertainty': unresolved, 'individual_reviewer_auroc_descriptive_only': individual,
            'primary_pooled': describe(primary, resamples, seed, min_valid),
            'primary_by_generator': {model: describe([r for r in primary if r['generator'] == model], resamples, seed, min_valid) for model in models},
            'logical_all_sensitivity': describe(sensitivity, resamples, seed, min_valid),
            'single_token_sensitivity_pooled_same_primary_reference': {
                'hard_tifa_unchanged': True, **describe(single_token, resamples, seed, min_valid)},
            'whole_judgment_vs_atom_all_descriptive_only': dict(whole_atom_comparison),
            'agreement_descriptive_only': {f'{a} / {b}': agreement(left, right) for (a, b), (left, right) in pair_answers.items()},
            'skills_descriptive_available_consensus_conditions': {
                name: {'conditions': row['conditions'], 'human_satisfaction_rate': row['human_yes']/row['conditions'],
                       'mean_soft_score': row['soft_sum']/row['conditions'], 'hard_judgment_errors': row['hard_errors']}
                for name, row in skills.items()},
            'no_causal_or_population_drift_claim': True, 'pilot_exploratory_not_confirmatory': True}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scoring', nargs='+', type=Path, required=True)
    parser.add_argument('--reviews', nargs='+', type=Path, required=True)
    parser.add_argument('--identity-map', type=Path, required=True)
    parser.add_argument('--panel', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--resamples', type=int, default=2000)
    parser.add_argument('--min-valid', type=int, default=200)
    parser.add_argument('--seed', type=int, default=6910)
    parser.add_argument('--allow-single-reviewer', action='store_true')
    parser.add_argument('--allow-incomplete', action='store_true')
    parser.add_argument('--allow-synthetic', action='store_true')
    args = parser.parse_args()
    if args.output.exists():
        raise FileExistsError(args.output)
    machine = load_scores(args.scoring)
    items, reviews, origin = load_reviews(args.reviews, args.identity_map, args.panel, machine, args.allow_synthetic)
    report = analyze(machine, items, reviews, args.resamples, args.seed, args.min_valid,
                     args.allow_single_reviewer, args.allow_incomplete)
    report.update(data_origin=origin, kind='synthetic_test_only' if origin == 'synthetic_test' else 'pilot_human_alignment_analysis',
                  panel_sha256=file_hash(args.panel), identity_map_sha256=file_hash(args.identity_map),
                  machine_evidence_sha256=digest({key: row['evidence_sha256'] for key, row in machine.items()}),
                  reviewer_export_sha256=[file_hash(p) for p in args.reviews], analysis_source_sha256=file_hash(Path(__file__)),
                  analysis_dependencies_sha256={name: file_hash(Path(__file__).with_name(name))
                                                for name in ('run_geneval2_scores.py', 'audit_geneval2_reproduction.py')})
    publish(args.output, report)
    print(json.dumps({'kind': report['kind'], 'eligible_primary_images': report['primary_pooled']['images']}))


if __name__ == '__main__':
    main()
