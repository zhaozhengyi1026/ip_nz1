"""Fix a label-independent 64-component development cost pilot (not runnable freeze)."""
import argparse
import csv
import hashlib
import json
from pathlib import Path


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def select_rows(rows, split, models):
    groups = [min(component) for component in split['development_components'][:64]]
    if len(groups) != 64 or len(set(groups)) != 64:
        raise ValueError('64 distinct development components required')
    selected = [row for row in rows if row['prompt_group'] in set(groups)]
    if len(selected) != 384 or len({row['sample_id'] for row in selected}) != 384:
        raise ValueError('64 by 6 complete unique images required')
    for group in groups:
        members = [row for row in selected if row['prompt_group'] == group]
        if (len(members) != 6 or {row['generator'] for row in members} != set(models)
                or any(row['experiment_pool'] != 'development' for row in members)
                or len({row['prompt'] for row in members}) != 1):
            raise ValueError('group identity/model/prompt mismatch')
    order = {group: index for index, group in enumerate(groups)}
    return sorted(selected, key=lambda row: (order[row['prompt_group']], models.index(row['generator'])))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    plan_path = Path('research/artifacts/genai_development_input_plan_2026-10-04.json')
    split_path = Path('research/artifacts/genai_prompt_split_freeze_2026-10-04.json')
    plan = json.loads(plan_path.read_text())
    if sha(args.manifest) != plan['manifest_sha256'] or sha(split_path) != plan['freeze_sha256']:
        raise ValueError('fixed development lineage changed')
    with args.manifest.open(encoding='utf-8', newline='') as handle:
        selected = select_rows(list(csv.DictReader(handle)), json.loads(split_path.read_text()), plan['models'])
    args.output.mkdir(parents=True, exist_ok=False)
    manifest = args.output / 'manifest.csv'
    with manifest.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(selected[0]), lineterminator='\n')
        writer.writeheader()
        writer.writerows(selected)
    receipt = dict(status='scope_fixed_not_runtime_ready', prompt_groups=64, planned_images=384,
                   selection='first 64 frozen development components; minimum ID in each; all six generators',
                   rating_inputs_read=False, reserve_rows=0, image_hashes_checked=False,
                   manifest_sha256=sha(manifest), source_manifest_sha256=sha(args.manifest),
                   split_sha256=sha(split_path), source_sha256=sha(Path(__file__)))
    with (args.output / 'receipt.json').open('x') as handle:
        json.dump(receipt, handle, indent=2)
    print(json.dumps(receipt))


if __name__ == '__main__':
    main()
