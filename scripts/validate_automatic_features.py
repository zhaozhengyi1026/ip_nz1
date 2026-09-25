#!/usr/bin/env python3
"""Validate selector-visible automatic features before any audit selection."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter
from pathlib import Path


FORBIDDEN_FIELDS = {
    "human_score_raw_1_5",
    "human_score_01",
    "human_total_score",
    "human_rater_count",
    "is_error",
    "error",
    "label",
}
REQUIRED_ID_FIELDS = {"sample_id", "prompt_group", "generator"}
REQUIRED_SCORE_FIELDS = {
    "judge_1_score",
    "judge_2_score",
    "audited_score",
    "disagreement",
    "atomic_score",
    "atomic_risk",
    "discrepancy",
    "complexity",
}


def parse_float(row: dict[str, str], field: str) -> float:
    try:
        value = float(row[field])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"invalid or missing numeric field {field!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"field {field!r} contains a non-finite value")
    return value


def validate_rows(rows: list[dict[str, str]], tolerance: float = 1e-6) -> dict[str, object]:
    if not rows:
        raise ValueError("automatic feature table is empty")
    fields = set(rows[0])
    forbidden = sorted(fields & FORBIDDEN_FIELDS)
    missing = sorted((REQUIRED_ID_FIELDS | REQUIRED_SCORE_FIELDS) - fields)
    if forbidden:
        raise ValueError(f"forbidden label-derived fields found: {forbidden}")
    if missing:
        raise ValueError(f"required fields missing: {missing}")

    ids = [row["sample_id"] for row in rows]
    if any(not value for value in ids):
        raise ValueError("sample_id values must be non-empty")
    if len(ids) != len(set(ids)):
        raise ValueError("sample_id values must be unique")
    if any(not row["prompt_group"] for row in rows):
        raise ValueError("prompt_group values must be non-empty")

    mismatch_counts = Counter()
    score_min = {field: float("inf") for field in REQUIRED_SCORE_FIELDS}
    score_max = {field: float("-inf") for field in REQUIRED_SCORE_FIELDS}
    generator_counts = Counter()
    prompt_groups = set()

    for row in rows:
        values = {field: parse_float(row, field) for field in REQUIRED_SCORE_FIELDS}
        for field, value in values.items():
            score_min[field] = min(score_min[field], value)
            score_max[field] = max(score_max[field], value)
        for field in (
            "judge_1_score",
            "judge_2_score",
            "audited_score",
            "disagreement",
            "atomic_score",
            "atomic_risk",
            "discrepancy",
        ):
            if not -tolerance <= values[field] <= 1 + tolerance:
                mismatch_counts[f"{field}_outside_0_1"] += 1
        if values["complexity"] < 0:
            mismatch_counts["negative_complexity"] += 1

        expected_q = (values["judge_1_score"] + values["judge_2_score"]) / 2
        expected_d = abs(values["judge_1_score"] - values["judge_2_score"])
        expected_c = abs(values["audited_score"] - values["atomic_score"])
        expected_atomic_risk = 1 - values["atomic_score"]
        if abs(values["audited_score"] - expected_q) > tolerance:
            mismatch_counts["audited_score_not_judge_mean"] += 1
        if abs(values["disagreement"] - expected_d) > tolerance:
            mismatch_counts["disagreement_mismatch"] += 1
        if abs(values["discrepancy"] - expected_c) > tolerance:
            mismatch_counts["discrepancy_mismatch"] += 1
        if abs(values["atomic_risk"] - expected_atomic_risk) > tolerance:
            mismatch_counts["atomic_risk_mismatch"] += 1

        generator_counts[row["generator"]] += 1
        prompt_groups.add(row["prompt_group"])

    return {
        "valid": not mismatch_counts,
        "rows": len(rows),
        "unique_prompt_groups": len(prompt_groups),
        "generator_counts": dict(sorted(generator_counts.items())),
        "mismatch_counts": dict(sorted(mismatch_counts.items())),
        "field_min": {field: score_min[field] for field in sorted(score_min)},
        "field_max": {field: score_max[field] for field in sorted(score_max)},
        "tolerance": tolerance,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("features", type=Path)
    parser.add_argument("--tolerance", type=float, default=1e-6)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    if args.tolerance < 0:
        raise ValueError("tolerance must be non-negative")
    with args.features.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    report = validate_rows(rows, args.tolerance)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2), encoding="utf-8")
    if not report["valid"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
