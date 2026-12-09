"""Post-result, fixed diagnostics of scale and direction in GenEval2 audit gaps."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path

from scipy.stats import spearmanr

try:
    from . import analyze_geneval2_budget_audit as audit
    from . import run_geneval2_scores as common
except ImportError:
    import analyze_geneval2_budget_audit as audit
    import run_geneval2_scores as common


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def dump(path, value):
    with Path(path).open('x', encoding='utf-8') as handle:
        json.dump(value, handle, ensure_ascii=False, indent=2, allow_nan=False)
        handle.write('\n')


def median(values):
    values = sorted(values)
    n = len(values)
    return None if not n else (values[(n - 1) // 2] + values[n // 2]) / 2


def geometric(values):
    return 0. if 0. in values else math.exp(sum(math.log(v) for v in values) / len(values))


def close_gm(actual, expected):
    if abs(actual - expected) > 4 * max(math.ulp(actual), math.ulp(expected)):
        raise ValueError('GM mismatch beyond established 4ULP platform allowance')


def grouped_rank_gap(rows, judge):
    result = [0.] * len(rows)
    for source in sorted({r['source'] for r in rows}):
        indexes = [i for i, r in enumerate(rows) if r['source'] == source]
        p = audit.midranks([rows[i]['scores'][judge]['vqa'] for i in indexes])
        g = audit.midranks([rows[i]['scores'][judge]['gm'] for i in indexes])
        for i, x, y in zip(indexes, p, g):
            result[i] = abs(x - y)
    return result


def control_orders(rows, judge, details):
    n = len(rows)
    tiebreak = lambda i: (audit.tie_key(rows[i]['sample_id']), i)
    conflict = [int(r['scores'][judge]['hard'] != details[r['sample_id']][judge]['hard_all_atoms']) for r in rows]
    hard_yes_low_gm = sorted(range(n), key=lambda i: (-rows[i]['scores'][judge]['hard'], rows[i]['scores'][judge]['gm'], *tiebreak(i)))
    conflict_order = sorted(range(n), key=lambda i: (-conflict[i], *tiebreak(i)))
    within_rank = grouped_rank_gap(rows, judge)
    within_order = sorted(range(n), key=lambda i: (-within_rank[i], *tiebreak(i)))
    return {'hard_conflict': conflict_order, 'yes_then_low_gm': hard_yes_low_gm, 'within_source_rank': within_order}


def endpoint(rows, humans, judge, indexes):
    errors = audit.errors(rows, humans, judge)
    shared = audit.shared_errors(rows, humans)
    chosen = [rows[i] for i in indexes]
    return {'images': len(indexes), 'captured': sum(errors[i] for i in indexes), 'shared_captured': sum(shared[i] for i in indexes),
            'fp': sum(r['scores'][judge]['hard'] == 1 and humans[r['sample_id']] == 0 for r in chosen),
            'fn': sum(r['scores'][judge]['hard'] == 0 and humans[r['sample_id']] == 1 for r in chosen),
            'source_counts': dict(Counter(r['source'] for r in chosen))}


def describe_group(rows, humans, judge, priorities, indexes):
    result = endpoint(rows, humans, judge, indexes)
    chosen = [rows[i] for i in indexes]
    result.update({'hard_yes': sum(r['scores'][judge]['hard'] for r in chosen),
        'both_scores_low_001': sum(r['scores'][judge]['vqa'] <= .001 and r['scores'][judge]['gm'] <= .001 for r in chosen),
        'both_scores_high_99': sum(r['scores'][judge]['vqa'] >= .99 and r['scores'][judge]['gm'] >= .99 for r in chosen),
        'median_vqa': median([r['scores'][judge]['vqa'] for r in chosen]),
        'median_gm': median([r['scores'][judge]['gm'] for r in chosen]),
        'median_raw_gap': median([priorities['raw_gap'][i] for i in indexes]),
        'median_rank_gap': median([priorities['rank_gap'][i] for i in indexes])})
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for key in ['audit-run', 'matched-rows', 'protocol', 'output']:
        p.add_argument('--' + key, type=Path, required=True)
    args = p.parse_args()
    if args.output.exists() or not args.output.resolve().is_relative_to(Path('Temp').resolve()):
        raise ValueError('fresh private project Temp output required')
    previous = read(args.audit_run / 'results/analysis.json')
    features = read(args.audit_run / 'features.json')
    refs = read(args.audit_run / 'references.json')
    manifest = read(args.audit_run / 'input-manifest.json')
    frozen = read(args.audit_run / 'results/selection-freeze.json')
    for key, path in [('features_sha256', args.audit_run / 'features.json'), ('manifest_sha256', args.audit_run / 'input-manifest.json'), ('analyzer_sha256', Path(audit.__file__))]:
        if previous['identity'][key] != common.file_hash(path):
            raise ValueError('previous frozen audit dependency changed')
    if previous['selection_sha256'] != common.file_hash(args.audit_run / 'results/selection-freeze.json'):
        raise ValueError('prior selections changed')
    for name, expected in manifest['original_input_sha256'].items():
        if common.file_hash(Path(name)) != expected:
            raise ValueError('prior input changed')
    if common.file_hash(args.matched_rows) != manifest['matched_rows_sha256']:
        raise ValueError('frozen matched rows changed')
    matched = {r['sample_id']: r for r in read(args.matched_rows)}
    humans = {r['sample_id']: r['human'] for r in refs}
    run_paths = {
        audit.JUDGES[0]: [Path('Temp/runs/20261107/geneval2-earlier-full-761129/scoring')],
        audit.JUDGES[1]: [Path('Temp/runs/20261019/geneval2-pilot-692364') / ('scoring-' + s) for s in ('sdxl', 'qwen_image')],
    }
    details = {r['sample_id']: {} for r in features}
    input_hashes = {str(args.matched_rows): common.file_hash(args.matched_rows)}
    checkpoints = 0
    task_identity = {}
    for judge, paths in run_paths.items():
        for run in paths:
            doc = read(run / 'run.json')
            input_hashes[str(run / 'run.json')] = common.file_hash(run / 'run.json')
            for t in doc['config']['tasks']:
                sid = t['sample_id']
                identity = {key: t[key] for key in ['sample_id', 'prompt_id', 'generator', 'image_sha256']}
                if sid in task_identity:
                    if task_identity[sid] != (identity, t['queries'], t['atom_count']):
                        raise ValueError('judge tasks do not match')
                else:
                    task_identity[sid] = (identity, t['queries'], t['atom_count'])
                if judge in details[sid]:
                    raise ValueError('duplicate task')
                records = []
                for q in t['queries']:
                    path = run / (sid + '--' + q['query_id'] + '.json')
                    record = common.read_checkpoint(path, doc['fingerprint'], q, identity)
                    if record is None:
                        raise ValueError('missing checkpoint')
                    input_hashes[str(path)] = common.file_hash(path)
                    records.append(record)
                checkpoints += len(records)
                atoms = [r['scores']['official_soft'] for r in records[1:]]
                single_atoms = [r['scores']['single_token_soft'] for r in records[1:]]
                whole = records[0]['scores']
                gm, single_gm = geometric(atoms), geometric(single_atoms)
                if whole['official_soft'] != matched[sid]['scores'][judge]['vqascore'] or whole['single_token_soft'] != matched[sid]['single_token_scores'][judge]['vqascore']:
                    raise ValueError('whole scores differ from fixed snapshot')
                close_gm(gm, matched[sid]['scores'][judge]['soft_tifa_gm'])
                close_gm(single_gm, matched[sid]['single_token_scores'][judge]['soft_tifa_gm'])
                details[sid][judge] = {'atom_count': t['atom_count'], 'question_count': len(atoms), 'hard_all_atoms': int(all(r['scores']['official_hard'] for r in records[1:])),
                    'single_vqa': whole['single_token_soft'], 'single_gm': matched[sid]['single_token_scores'][judge]['soft_tifa_gm'],
                    'multitoken_exclusion_question_count': sum(bool(r['scores']['excluded_multitoken_aliases']) for r in records[1:]),
                    'gm': gm, 'atom_mean': sum(atoms) / len(atoms), 'min_atom': min(atoms)}
    if checkpoints != 2136 or len(details) != 128 or any(set(d) != set(audit.JUDGES) for d in details.values()):
        raise ValueError('complete fixed query grid required')
    args.output.mkdir(parents=True)
    dump(args.output / 'input-freeze.json', {'protocol_sha256': common.file_hash(args.protocol), 'diagnostic_source_sha256': common.file_hash(Path(__file__)),
        'prior_analysis_sha256': common.file_hash(args.audit_run / 'results/analysis.json'), 'frozen_selection_sha256': previous['selection_sha256'], 'input_sha256': input_hashes})
    pools = audit.get_pools(features, manifest)
    out = {'scope': 'post_result_mechanism_diagnosis_not_new_confirmatory_selector', 'new_inference': False, 'checkpoints_verified': checkpoints,
        'input_freeze_sha256': common.file_hash(args.output / 'input-freeze.json'), 'pools': {}}
    private = {}
    for pool, rows in pools.items():
        b = audit.budget(len(rows), .1)
        out['pools'][pool] = {}
        private[pool] = {}
        for judge in audit.JUDGES:
            priority = audit.priorities(rows, judge)
            selected = audit.selected_indices(rows, judge, .1)
            original = {m: [rows[i]['sample_id'] for i in ids] for m, ids in selected.items()}
            if original != frozen['selections'][pool][judge]['0.1']:
                raise ValueError('original selector replay differs')
            raw, rank = set(selected['raw_gap']), set(selected['rank_gap'])
            groups = {'raw_only': sorted(raw - rank), 'rank_only': sorted(rank - raw), 'intersection': sorted(raw & rank)}
            description = {name: describe_group(rows, humans, judge, priority, ids) for name, ids in groups.items()}
            controls = {name: order[:b] for name, order in control_orders(rows, judge, details).items()}
            control_summary = {name: {**endpoint(rows, humans, judge, ids), 'overlap_with_raw': len(raw & set(ids)), 'overlap_with_rank': len(rank & set(ids))} for name, ids in controls.items()}
            single_rows = [{**r, 'scores': {j: {'vqa': details[r['sample_id']][j]['single_vqa'], 'gm': details[r['sample_id']][j]['single_gm'], 'hard': r['scores'][j]['hard']} for j in audit.JUDGES}} for r in rows]
            single_selected = audit.selected_indices(single_rows, judge, .1)
            single_summary = {name: {**endpoint(rows, humans, judge, ids), 'overlap_with_official': len(set(ids) & set(selected[name]))} for name, ids in single_selected.items()}
            gaps = [rows[i]['scores'][judge]['vqa'] - rows[i]['scores'][judge]['gm'] for i in selected['raw_gap']]
            signed_ids = [i for i in selected['raw_gap'] if rows[i]['scores'][judge]['vqa'] >= rows[i]['scores'][judge]['gm']]
            identity_error = max([abs(priority['raw_gap'][i] - ((1 - rows[i]['scores'][judge]['gm']) - (1 - rows[i]['scores'][judge]['vqa']))) for i in signed_ids], default=0.)
            questions = {source: [details[r['sample_id']][judge]['question_count'] for r in rows if source == 'pooled' or r['source'] == source] for source in ['pooled', 'sdxl', 'qwen_image']}
            correlations = {}
            for source, qs in questions.items():
                ids = [i for i, r in enumerate(rows) if source == 'pooled' or r['source'] == source]
                correlations[source] = float(spearmanr(qs, [priority['raw_gap'][i] for i in ids]).statistic) if len(set(qs)) > 1 else None
            out['pools'][pool][judge] = {'budget': b, 'groups': description, 'posthoc_controls': control_summary,
                'single_token_sensitivity': single_summary, 'single_token_max_vqa_change': max(abs(r['scores'][judge]['vqa'] - details[r['sample_id']][judge]['single_vqa']) for r in rows),
                'single_token_max_gm_change': max(abs(r['scores'][judge]['gm'] - details[r['sample_id']][judge]['single_gm']) for r in rows),
                'raw_selected_positive_gap': sum(v > 0 for v in gaps), 'raw_selected_vqa_ge_99': sum(rows[i]['scores'][judge]['vqa'] >= .99 for i in selected['raw_gap']),
                'raw_selected_conflict_count': sum(rows[i]['scores'][judge]['hard'] != details[rows[i]['sample_id']][judge]['hard_all_atoms'] for i in selected['raw_gap']),
                'raw_selected_positive_gap_identity_error': identity_error,
                'question_count_range': [min(questions['pooled']), max(questions['pooled'])],
                'question_count_raw_gap_spearman': correlations,
                'actual_question_count_differs_from_atom_count': sum(details[r['sample_id']][judge]['question_count'] != details[r['sample_id']][judge]['atom_count'] for r in rows),
                'machine_hard_conflicts_in_pool': sum(r['scores'][judge]['hard'] != details[r['sample_id']][judge]['hard_all_atoms'] for r in rows)}
            private[pool][judge] = {'control_ids': {name: [rows[i]['sample_id'] for i in ids] for name, ids in controls.items()},
                'single_ids': {name: [rows[i]['sample_id'] for i in ids] for name, ids in single_selected.items()},
                'group_ids': {name: [rows[i]['sample_id'] for i in ids] for name, ids in groups.items()}}
    dump(args.output / 'private-derived-rows.json', details)
    dump(args.output / 'private-diagnostic-selections.json', private)
    dump(args.output / 'analysis.json', out)
    print(json.dumps({'checkpoints_verified': checkpoints, 'primary128': out['pools']['primary128']}, ensure_ascii=False))


if __name__ == '__main__':
    main()
