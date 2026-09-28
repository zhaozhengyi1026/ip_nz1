#!/usr/bin/env python3
"""Apply frozen development calibrators to a label-free raw test feature table."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any

try:
    from .calibrate_automatic_features import OUTPUT_FIELDS, _bool, _float, predict, sha256
except ImportError:
    from calibrate_automatic_features import OUTPUT_FIELDS, _bool, _float, predict, sha256


def apply_models(raw: list[dict[str, str]], models: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    if set(models) != {"judge_1", "judge_2", "atomic"}:
        raise ValueError("calibration receipt must contain judge_1, judge_2, and atomic models")
    output: list[dict[str, Any]] = []
    for row in raw:
        sample_id = row.get("sample_id", "")
        if not sample_id:
            raise ValueError("raw features contain an empty sample_id")
        j1 = predict(models["judge_1"], _float(row.get("judge_1_score_raw"), "judge_1_score_raw", sample_id))
        j2 = predict(models["judge_2"], _float(row.get("judge_2_score_raw"), "judge_2_score_raw", sample_id))
        audited = (j1 + j2) / 2
        failed = _bool(row.get("atomic_failure"), "atomic_failure", sample_id)
        calibrated: dict[str, Any] = {field: row.get(field, "") for field in OUTPUT_FIELDS}
        calibrated.update({
            "judge_1_score": j1, "judge_2_score": j2,
            "audited_score": audited, "disagreement": abs(j1 - j2),
        })
        if failed:
            for field in ("atomic_score", "atomic_risk", "discrepancy", "discrepancy_overestimate", "complexity"):
                calibrated[field] = ""
        else:
            atomic = predict(models["atomic"], _float(row.get("atomic_mean_raw"), "atomic_mean_raw", sample_id))
            calibrated.update({
                "atomic_score": atomic,
                "atomic_risk": 1 - atomic,
                "discrepancy": abs(audited - atomic),
                "discrepancy_overestimate": max(audited - atomic, 0),
                "complexity": int(row["atomic_question_count"]),
            })
        output.append(calibrated)
    ids = [row["sample_id"] for row in output]
    if len(ids) != len(set(ids)):
        raise ValueError("raw features contain duplicate sample_id values")
    return output


def apply_frozen(
    *, raw_path: Path, calibration_receipt_path: Path, output_path: Path,
    receipt_path: Path, expected_rows: int | None,
) -> dict[str, Any]:
    with raw_path.open(newline="", encoding="utf-8-sig") as handle:
        raw = list(csv.DictReader(handle))
    if expected_rows is not None and len(raw) != expected_rows:
        raise ValueError(f"raw feature table has {len(raw)} rows; expected {expected_rows}")
    calibration_receipt = json.loads(calibration_receipt_path.read_text(encoding="utf-8"))
    if (
        calibration_receipt.get("schema_version") != 1
        or calibration_receipt.get("calibration_type") != "development_only_oof_model_selection"
        or calibration_receipt.get("human_labels_read") is not True
        or calibration_receipt.get("human_labels_written_to_features") is not False
    ):
        raise ValueError("invalid frozen development-calibration receipt")
    calibration = calibration_receipt.get("calibration")
    if not isinstance(calibration, dict) or not isinstance(calibration.get("models"), dict):
        raise ValueError("calibration receipt does not contain frozen models")
    rows = apply_models(raw, calibration["models"])
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    receipt = {
        "schema_version": 1,
        "application_type": "frozen_development_calibration_to_label_free_test",
        "human_labels_read": False,
        "rows": len(rows),
        "atomic_failure_rows": sum(_bool(row["atomic_failure"], "atomic_failure", row["sample_id"]) for row in raw),
        "input_sha256": {
            "raw_features": sha256(raw_path),
            "calibration_receipt": sha256(calibration_receipt_path),
        },
        "output_sha256": sha256(output_path),
        "implementation_sha256": sha256(Path(__file__).resolve()),
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-features", type=Path, required=True)
    parser.add_argument("--calibration-receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, required=True)
    args = parser.parse_args()
    result = apply_frozen(
        raw_path=args.raw_features, calibration_receipt_path=args.calibration_receipt,
        output_path=args.output, receipt_path=args.receipt, expected_rows=args.expected_rows,
    )
    print(f"wrote {args.output}: {result['rows']} rows; receipt={args.receipt}")


if __name__ == "__main__":
    main()
