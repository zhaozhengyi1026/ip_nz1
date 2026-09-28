#!/usr/bin/env python3
"""One-way formal-test label reveal gated by a complete selection freeze."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any

try:
    from .freeze_test_audit_selections import freeze, sha256
except ImportError:
    from freeze_test_audit_selections import freeze, sha256


OUTPUT_FIELDS = (
    "sample_id", "human_score_raw_1_5", "human_score_01", "human_rater_count",
)


def canonical_digest(value: Any) -> str:
    payload = json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def validate_selection_freeze(
    *, selection_freeze_path: Path, feature_path: Path, manifest_path: Path,
    calibration_application_receipt_path: Path,
) -> dict[str, Any]:
    frozen = json.loads(selection_freeze_path.read_text(encoding="utf-8"))
    if (
        frozen.get("schema_version") != 1
        or frozen.get("freeze_type") != "formal_test_label_blind_audit_selections"
        or frozen.get("human_labels_read") is not False
    ):
        raise ValueError("invalid formal-test selection freeze header")
    expected = freeze(
        feature_path=feature_path, manifest_path=manifest_path,
        calibration_application_receipt_path=calibration_application_receipt_path,
    )
    if frozen != expected:
        raise ValueError(
            "selection freeze does not exactly match current label-blind inputs and protocol"
        )
    return frozen


def reveal(
    *, manifest_path: Path, feature_path: Path, selection_freeze_path: Path,
    calibration_application_receipt_path: Path, label_vault_path: Path,
    output_path: Path, receipt_path: Path,
    expected_rows: int = 2600,
) -> dict[str, Any]:
    frozen = validate_selection_freeze(
        selection_freeze_path=selection_freeze_path,
        feature_path=feature_path,
        manifest_path=manifest_path,
        calibration_application_receipt_path=calibration_application_receipt_path,
    )
    with manifest_path.open(newline="", encoding="utf-8-sig") as handle:
        manifest = list(csv.DictReader(handle))
    if len(manifest) != expected_rows:
        raise ValueError(f"manifest has {len(manifest)} rows; expected {expected_rows}")
    ids = [row.get("sample_id", "") for row in manifest]
    if any(not sample_id for sample_id in ids) or len(ids) != len(set(ids)):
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
        raise ValueError(f"label vault is missing {len(missing)} frozen formal-test IDs")

    ordered = [selected[sample_id] for sample_id in ids]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(ordered)
    receipt = {
        "schema_version": 1,
        "extraction_type": "frozen_formal_test_labels_after_selection_freeze",
        "manifest_rows": len(manifest),
        "feature_rows": frozen["feature_rows"],
        "label_vault_rows_scanned": scanned,
        "output_rows": len(ordered),
        "test_labels_exported": True,
        "selection_freeze_verified": True,
        "selection_freeze_canonical_sha256": canonical_digest(frozen),
        "input_sha256": {
            "manifest": sha256(manifest_path),
            "automatic_features": sha256(feature_path),
            "selection_freeze": sha256(selection_freeze_path),
            "calibration_application_receipt": sha256(calibration_application_receipt_path),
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
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--selection-freeze", type=Path, required=True)
    parser.add_argument("--calibration-application-receipt", type=Path, required=True)
    parser.add_argument("--label-vault", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, default=2600)
    args = parser.parse_args()
    receipt = reveal(
        manifest_path=args.manifest, feature_path=args.features,
        selection_freeze_path=args.selection_freeze,
        calibration_application_receipt_path=args.calibration_application_receipt,
        label_vault_path=args.label_vault, output_path=args.output,
        receipt_path=args.receipt, expected_rows=args.expected_rows,
    )
    print(f"revealed {receipt['output_rows']} frozen formal-test labels to {args.output}")


if __name__ == "__main__":
    main()
