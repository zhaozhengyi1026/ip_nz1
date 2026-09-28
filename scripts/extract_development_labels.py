#!/usr/bin/env python3
"""Extract only frozen development labels from a larger hidden-label vault."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any


OUTPUT_FIELDS = (
    "sample_id", "human_score_raw_1_5", "human_score_01", "human_rater_count",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_labels(
    *, manifest_path: Path, label_vault_path: Path, output_path: Path,
    receipt_path: Path, expected_rows: int | None = 400,
) -> dict[str, Any]:
    with manifest_path.open(newline="", encoding="utf-8-sig") as handle:
        manifest = list(csv.DictReader(handle))
    if expected_rows is not None and len(manifest) != expected_rows:
        raise ValueError(f"manifest has {len(manifest)} rows; expected {expected_rows}")
    ids = [row.get("sample_id", "") for row in manifest]
    if not ids or any(not item for item in ids) or len(ids) != len(set(ids)):
        raise ValueError("manifest sample_id values must be non-empty and unique")
    target = set(ids)
    selected: dict[str, dict[str, str]] = {}
    scanned = 0
    with label_vault_path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or [])
        missing_fields = sorted(set(OUTPUT_FIELDS) - fields)
        if missing_fields:
            raise ValueError(f"label vault missing fields: {missing_fields}")
        for row in reader:
            scanned += 1
            sample_id = row.get("sample_id", "")
            if sample_id not in target:
                continue
            if sample_id in selected:
                raise ValueError(f"duplicate target sample_id in label vault: {sample_id}")
            selected[sample_id] = {field: row[field] for field in OUTPUT_FIELDS}
    missing = sorted(target - set(selected))
    if missing:
        raise ValueError(f"label vault is missing {len(missing)} frozen development IDs")
    ordered = [selected[sample_id] for sample_id in ids]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered)
    receipt = {
        "schema_version": 1,
        "extraction_type": "frozen_replacement_development_labels_only",
        "manifest_rows": len(manifest),
        "label_vault_rows_scanned": scanned,
        "output_rows": len(ordered),
        "test_labels_exported": False,
        "input_sha256": {
            "manifest": sha256(manifest_path),
            "label_vault": sha256(label_vault_path),
        },
        "output_sha256": sha256(output_path),
        "implementation_sha256": sha256(Path(__file__).resolve()),
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--label-vault", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, default=400)
    args = parser.parse_args()
    receipt = extract_labels(
        manifest_path=args.manifest, label_vault_path=args.label_vault,
        output_path=args.output, receipt_path=args.receipt, expected_rows=args.expected_rows,
    )
    print(f"extracted {receipt['output_rows']} frozen development labels to {args.output}")


if __name__ == "__main__":
    main()
