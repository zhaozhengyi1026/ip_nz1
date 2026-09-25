#!/usr/bin/env python3
"""Prompt-cluster paired bootstrap for differences between two audit selections."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import defaultdict
from pathlib import Path

try:
    from .evaluate_audit_selection import number, read_unique
except ImportError:  # Direct execution: python scripts/bootstrap_audit_difference.py
    from evaluate_audit_selection import number, read_unique


METRICS = ("error_recall", "precision", "captured_error_mass_fraction")


def percentile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    if not ordered:
        raise ValueError("cannot calculate a percentile of an empty list")
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def metric_values(
    sample_ids: list[str],
    selected_ids: set[str],
    errors: dict[str, float],
    threshold: float,
) -> dict[str, float | None]:
    error_count = sum(errors[sample_id] > threshold for sample_id in sample_ids)
    selected_count = sum(sample_id in selected_ids for sample_id in sample_ids)
    captured_count = sum(
        sample_id in selected_ids and errors[sample_id] > threshold
        for sample_id in sample_ids
    )
    total_mass = sum(errors[sample_id] for sample_id in sample_ids)
    captured_mass = sum(
        errors[sample_id] for sample_id in sample_ids if sample_id in selected_ids
    )
    return {
        "error_recall": captured_count / error_count if error_count else None,
        "precision": captured_count / selected_count if selected_count else None,
        "captured_error_mass_fraction": captured_mass / total_mass if total_mass else None,
    }


def bootstrap_differences(
    features: dict[str, dict[str, str]],
    labels: dict[str, dict[str, str]],
    selection_a: set[str],
    selection_b: set[str],
    threshold: float,
    replicates: int,
    seed: int,
) -> dict[str, object]:
    if set(features) != set(labels):
        raise ValueError("features and labels must contain the same sample IDs")
    pool_ids = set(features)
    if not selection_a <= pool_ids or not selection_b <= pool_ids:
        raise ValueError("a selection contains IDs outside the feature pool")
    if replicates <= 0:
        raise ValueError("replicates must be positive")

    groups: dict[str, list[str]] = defaultdict(list)
    errors = {}
    for sample_id, row in features.items():
        group = row.get("prompt_group")
        if not group:
            raise ValueError("features must contain non-empty prompt_group values")
        groups[group].append(sample_id)
        errors[sample_id] = abs(
            number(row, "audited_score") - number(labels[sample_id], "human_score_01")
        )

    observed_a = metric_values(list(pool_ids), selection_a, errors, threshold)
    observed_b = metric_values(list(pool_ids), selection_b, errors, threshold)
    group_names = sorted(groups)
    rng = random.Random(seed)
    differences: dict[str, list[float]] = {metric: [] for metric in METRICS}
    skipped = {metric: 0 for metric in METRICS}

    for _ in range(replicates):
        sampled_ids = []
        for _ in group_names:
            sampled_group = group_names[rng.randrange(len(group_names))]
            sampled_ids.extend(groups[sampled_group])
        values_a = metric_values(sampled_ids, selection_a, errors, threshold)
        values_b = metric_values(sampled_ids, selection_b, errors, threshold)
        for metric in METRICS:
            if values_a[metric] is None or values_b[metric] is None:
                skipped[metric] += 1
            else:
                differences[metric].append(values_a[metric] - values_b[metric])

    results = {}
    for metric in METRICS:
        observed_difference = (
            observed_a[metric] - observed_b[metric]
            if observed_a[metric] is not None and observed_b[metric] is not None
            else None
        )
        values = differences[metric]
        results[metric] = {
            "method_a": observed_a[metric],
            "method_b": observed_b[metric],
            "difference_a_minus_b": observed_difference,
            "ci95_low": percentile(values, 0.025) if values else None,
            "ci95_high": percentile(values, 0.975) if values else None,
            "valid_replicates": len(values),
            "skipped_replicates": skipped[metric],
        }
    return {
        "cluster_unit": "prompt_group",
        "cluster_count": len(groups),
        "pool_size": len(pool_ids),
        "error_threshold": threshold,
        "replicates": replicates,
        "seed": seed,
        "metrics": results,
    }


def selection_ids(path: Path) -> set[str]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or "sample_id" not in rows[0]:
        raise ValueError(f"{path} is empty or lacks sample_id")
    ids = [row["sample_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError(f"{path} contains duplicate sample IDs")
    return set(ids)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--selection-a", type=Path, required=True)
    parser.add_argument("--selection-b", type=Path, required=True)
    parser.add_argument("--error-threshold", type=float, required=True)
    parser.add_argument("--replicates", type=int, default=2000)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    result = bootstrap_differences(
        read_unique(args.features),
        read_unique(args.labels),
        selection_ids(args.selection_a),
        selection_ids(args.selection_b),
        args.error_threshold,
        args.replicates,
        args.seed,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
