#!/usr/bin/env python3
"""Summarize random audit selection across many seeds."""

from __future__ import annotations

import argparse
import json
import math
import statistics
from pathlib import Path

try:
    from .evaluate_audit_selection import evaluate, read_unique
    from .select_for_audit import read_rows, select
except ImportError:  # Direct script execution.
    from evaluate_audit_selection import evaluate, read_unique
    from select_for_audit import read_rows, select


METRICS = (
    "error_recall",
    "precision",
    "captured_error_mass_fraction",
    "unselected_mean_error",
    "common_error_recall",
)


def quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def summarize_random(
    feature_rows: list[dict[str, str]],
    labels: dict[str, dict[str, str]],
    budget: int,
    seeds: list[int],
    error_threshold: float,
    agreement_threshold: float | None,
) -> dict[str, object]:
    features = {row["sample_id"]: row for row in feature_rows}
    if len(features) != len(feature_rows):
        raise ValueError("feature rows contain duplicate sample IDs")
    per_seed = []
    for seed in seeds:
        chosen = select(feature_rows, "random", budget, seed, alpha=0.5)
        selection = {row["sample_id"]: {"sample_id": row["sample_id"]} for row in chosen}
        result = evaluate(
            features,
            labels,
            selection,
            error_threshold,
            agreement_threshold,
        )
        per_seed.append({"seed": seed, **result})

    summary = {}
    for metric in METRICS:
        values = [row[metric] for row in per_seed if row.get(metric) is not None]
        if not values:
            summary[metric] = {
                "mean": None,
                "sample_std": None,
                "min": None,
                "max": None,
                "q025": None,
                "q975": None,
                "valid_seeds": 0,
            }
            continue
        summary[metric] = {
            "mean": statistics.fmean(values),
            "sample_std": statistics.stdev(values) if len(values) > 1 else 0.0,
            "min": min(values),
            "max": max(values),
            "q025": quantile(values, 0.025),
            "q975": quantile(values, 0.975),
            "valid_seeds": len(values),
        }
    return {
        "pool_size": len(feature_rows),
        "budget": budget,
        "seed_count": len(seeds),
        "error_threshold": error_threshold,
        "agreement_threshold": agreement_threshold,
        "summary": summary,
        "per_seed": per_seed,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    budget = parser.add_mutually_exclusive_group(required=True)
    budget.add_argument("--budget", type=int)
    budget.add_argument("--budget-fraction", type=float)
    parser.add_argument("--seed-start", type=int, default=0)
    parser.add_argument("--num-seeds", type=int, default=100)
    parser.add_argument("--error-threshold", type=float, required=True)
    parser.add_argument("--agreement-threshold", type=float)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    feature_rows = read_rows(args.features)
    if args.num_seeds <= 0:
        raise ValueError("num seeds must be positive")
    if args.budget is not None:
        chosen_budget = args.budget
    else:
        if not 0 < args.budget_fraction <= 1:
            raise ValueError("budget fraction must be in (0, 1]")
        chosen_budget = max(1, math.ceil(len(feature_rows) * args.budget_fraction))
    result = summarize_random(
        feature_rows,
        read_unique(args.labels),
        chosen_budget,
        list(range(args.seed_start, args.seed_start + args.num_seeds)),
        args.error_threshold,
        args.agreement_threshold,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
