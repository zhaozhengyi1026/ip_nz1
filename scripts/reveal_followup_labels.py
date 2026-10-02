"""Export labels only after complete freeze and independent ranking gates."""
import argparse
import csv
import json
from pathlib import Path
try:
    from .evaluate_followup_selections import verify
    from .freeze_followup_selections import sha256
    from .extract_development_labels import OUTPUT_FIELDS
except ImportError:
    from evaluate_followup_selections import verify
    from freeze_followup_selections import sha256
    from extract_development_labels import OUTPUT_FIELDS


def reveal(freeze_path, features, manifest, application, vault, output, receipt):
    if output.exists() or receipt.exists():
        raise FileExistsError('labels/receipt must not be overwritten')
    if 'hidden_labels' not in output.name and 'Temp' not in output.parts:
        raise ValueError('use an ignored hidden_labels CSV or repository Temp')
    saved = verify(freeze_path, features, manifest, application)
    with manifest.open(encoding='utf-8-sig', newline='') as handle:
        ids = [r['sample_id'] for r in csv.DictReader(handle)]
    target, selected = set(ids), {}
    # First vault read is strictly after the complete selection gates.
    with vault.open(encoding='utf-8-sig', newline='') as handle:
        reader = csv.DictReader(handle)
        if not set(OUTPUT_FIELDS) <= set(reader.fieldnames or []):
            raise ValueError('label vault missing required fields')
        for row in reader:
            sid = row['sample_id']
            if sid in target:
                if sid in selected:
                    raise ValueError('duplicate follow-up label')
                selected[sid] = {k:row[k] for k in OUTPUT_FIELDS}
    if set(selected) != target:
        raise ValueError('label vault missing follow-up members')
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open('x', encoding='utf-8', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(selected[sid] for sid in ids)
    receipt.parent.mkdir(parents=True, exist_ok=True)
    result = dict(analysis_status=saved['analysis_status'], output_rows=len(ids),
        selection_freeze_verified=True, independent_rankings_verified=True,
        selection_freeze_sha256=sha256(freeze_path), label_vault_sha256=sha256(vault),
        output_sha256=sha256(output), implementation_sha256=sha256(Path(__file__)))
    with receipt.open('x', encoding='utf-8') as handle:
        json.dump(result, handle, indent=2)
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('freeze','features','manifest','calibration-application','label-vault','output','receipt'):
        p.add_argument('--'+name,type=Path,required=True)
    a = p.parse_args()
    print(json.dumps(reveal(a.freeze,a.features,a.manifest,a.calibration_application,
        a.label_vault,a.output,a.receipt)))


if __name__ == '__main__':
    main()
