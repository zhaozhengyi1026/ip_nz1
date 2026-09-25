#!/usr/bin/env python3
"""Evaluate a frozen audit selection after hidden human labels are revealed."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path


def read_unique(path: Path) -> dict[str, dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or "sample_id" not in rows[0]:
        raise ValueError(f"{path} is empty or lacks sample_id")
    indexed = {row["sample_id"]: row for row in rows}
    if len(indexed) != len(rows):
        raise ValueError(f"{path} contains duplicate sample_id values")
    return indexed


def number(row: dict[str, str], field: str) -> float:
    try:
        value = float(row[field])
    except (KeyError, TypeError, ValueError) as error:
        raise ValueError(f"invalid or missing field {field!r}") from error
    if not math.isfinite(value):
        raise ValueError(f"field {field!r} contains a non-finite value")
    return value


def evaluate(
    features: dict[str, dict[str, str]],
    labels: dict[str, dict[str, str]],
    selected: dict[str, dict[str, str]],
    threshold: float,
    agreement_threshold: float | None = None,
) -> dict[str, object]:
    pool_ids = set(features)
    if set(labels) != pool_ids:
        raise ValueError("features and hidden labels must contain the same sample IDs")
    unknown = set(selected) - pool_ids
    if unknown:
        raise ValueError(f"selection contains {len(unknown)} IDs outside the pool")

    errors = {}
    for sample_id in pool_ids:
        q = number(features[sample_id], "audited_score")
        y = number(labels[sample_id], "human_score_01")
        errors[sample_id] = abs(q - y)

    error_ids = {sample_id for sample_id, error in errors.items() if error > threshold}
    selected_ids = set(selected)
    captured_errors = error_ids & selected_ids
    total_mass = sum(errors.values())
    captured_mass = sum(errors[sample_id] for sample_id in selected_ids)
    unselected_ids = pool_ids - selected_ids
    result = {
        "pool_size": len(pool_ids),
        "budget": len(selected_ids),
        "budget_fraction": len(selected_ids) / len(pool_ids),
        "error_threshold": threshold,
        "error_events": len(error_ids),
        "captured_error_events": len(captured_errors),
        "error_recall": len(captured_errors) / len(error_ids) if error_ids else None,
        "precision": len(captured_errors) / len(selected_ids) if selected_ids else None,
        "total_error_mass": total_mass,
        "captured_error_mass": captured_mass,
        "captured_error_mass_fraction": captured_mass / total_mass if total_mass else None,
        "unselected_mean_error": (
            sum(errors[sample_id] for sample_id in unselected_ids) / len(unselected_ids)
            if unselected_ids
            else None
        ),
    }
    if agreement_threshold is not None:
        common_error_ids = set()
        agreement_region_ids = set()
        for sample_id in pool_ids:
            s1 = number(features[sample_id], "judge_1_score")
            s2 = number(features[sample_id], "judge_2_score")
            y = number(labels[sample_id], "human_score_01")
            if abs(s1 - s2) <= agreement_threshold:
                agreement_region_ids.add(sample_id)
                if (
                    abs(s1 - y) > threshold
                    and abs(s2 - y) > threshold
                    and (s1 - y) * (s2 - y) > 0
                ):
                    common_error_ids.add(sample_id)
        captured_common = common_error_ids & selected_ids
        result.update(
            {
                "agreement_threshold": agreement_threshold,
                "agreement_region_size": len(agreement_region_ids),
                "common_error_events": len(common_error_ids),
                "captured_common_error_events": len(captured_common),
                "common_error_recall": (
                    len(captured_common) / len(common_error_ids)
                    if common_error_ids
                    else None
                ),
            }
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--selection", type=Path, required=True)
    parser.add_argument("--error-threshold", type=float, required=True)
    parser.add_argument("--agreement-threshold", type=float)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    if args.error_threshold < 0:
        raise ValueError("error threshold must be non-negative")
    if args.agreement_threshold is not None and args.agreement_threshold < 0:
        raise ValueError("agreement threshold must be non-negative")
    result = evaluate(
        read_unique(args.features),
        read_unique(args.labels),
        read_unique(args.selection),
        args.error_threshold,
        args.agreement_threshold,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
