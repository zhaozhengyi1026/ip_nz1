#!/usr/bin/env python3
"""Select prompt-image samples for human audit without reading human labels."""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from pathlib import Path


METHOD_FEATURES = {
    "disagreement": ("disagreement",),
    "complexity": ("complexity",),
    "atomic_only": ("atomic_risk",),
    "discrepancy": ("discrepancy",),
    "combined": ("disagreement", "discrepancy"),
}
FORBIDDEN_LABEL_FIELDS = {
    "human_total_score",
    "human_rater_count",
    "human_score_raw_1_5",
    "human_score_01",
    "label",
    "error",
    "is_error",
}
ATOMIC_FAILURE_STRATUM_SEED = 6910


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError("automatic feature file is empty")
    leaked = FORBIDDEN_LABEL_FIELDS.intersection(rows[0])
    if leaked:
        raise ValueError(f"automatic feature file contains forbidden label fields: {sorted(leaked)}")
    if "sample_id" not in rows[0]:
        raise ValueError("automatic feature file must contain sample_id")
    ids = [row["sample_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("sample_id values must be unique")
    return rows


def numeric_column(rows: list[dict[str, str]], name: str) -> list[float]:
    values = []
    for row in rows:
        try:
            value = float(row[name])
        except (KeyError, TypeError, ValueError) as error:
            raise ValueError(f"invalid or missing numeric feature {name!r}") from error
        if not math.isfinite(value):
            raise ValueError(f"feature {name!r} contains a non-finite value")
        values.append(value)
    return values


def atomic_failure(row: dict[str, str]) -> bool:
    value = row.get("atomic_failure", "false").strip().lower()
    if value not in {"true", "false"}:
        raise ValueError("atomic_failure must be true or false")
    return value == "true"


def _rank_rows(
    rows: list[dict[str, str]], method: str, seed: int, alpha: float
) -> list[tuple[int, float | None]]:
    """Rank one stratum. Atomic failures are never passed to this function."""
    if method == "random":
        rng = random.Random(seed)
        indices = list(range(len(rows)))
        rng.shuffle(indices)
        return [(index, None) for index in indices]
    if method == "combined":
        disagreement = percentile_ranks(numeric_column(rows, "disagreement"))
        discrepancy = percentile_ranks(numeric_column(rows, "discrepancy"))
        scores = [alpha * d + (1.0 - alpha) * c for d, c in zip(disagreement, discrepancy)]
    else:
        if method not in METHOD_FEATURES:
            raise ValueError(f"unknown method: {method}")
        scores = numeric_column(rows, METHOD_FEATURES[method][0])
    return sorted(enumerate(scores), key=lambda item: (-item[1], rows[item[0]]["sample_id"]))


def percentile_ranks(values: list[float]) -> list[float]:
    """Average-tie ranks scaled to [0, 1]."""
    n = len(values)
    if n == 1:
        return [0.0]
    order = sorted(range(n), key=lambda index: values[index])
    result = [0.0] * n
    start = 0
    while start < n:
        end = start + 1
        while end < n and values[order[end]] == values[order[start]]:
            end += 1
        average_rank = (start + end - 1) / 2
        percentile = average_rank / (n - 1)
        for position in range(start, end):
            result[order[position]] = percentile
        start = end
    return result


def select(
    rows: list[dict[str, str]], method: str, budget: int, seed: int, alpha: float
) -> list[dict[str, object]]:
    if not 0 < budget <= len(rows):
        raise ValueError("budget must be between 1 and the pool size")
    if not 0.0 <= alpha <= 1.0:
        raise ValueError("alpha must be in [0, 1]")

    available = [(index, row) for index, row in enumerate(rows) if not atomic_failure(row)]
    failed = [(index, row) for index, row in enumerate(rows) if atomic_failure(row)]

    # Frozen label-blind missingness policy: every method receives the same
    # proportional failure-stratum budget. No missing atomic score is imputed.
    failed_budget = math.floor(budget * len(failed) / len(rows) + 0.5)
    failed_budget = min(failed_budget, len(failed))
    available_budget = budget - failed_budget
    if available_budget > len(available):
        overflow = available_budget - len(available)
        available_budget -= overflow
        failed_budget += overflow

    available_rows = [row for _, row in available]
    available_ranked = _rank_rows(available_rows, method, seed, alpha)
    rng = random.Random(ATOMIC_FAILURE_STRATUM_SEED)
    failed_positions = list(range(len(failed)))
    rng.shuffle(failed_positions)

    ranked: list[tuple[int, float | None, str, int]] = []
    for stratum_rank, (position, score) in enumerate(available_ranked[:available_budget], 1):
        ranked.append((available[position][0], score, "atomic_available", stratum_rank))
    for stratum_rank, position in enumerate(failed_positions[:failed_budget], 1):
        ranked.append((failed[position][0], None, "atomic_failure", stratum_rank))

    selected = []
    for rank, (index, score, stratum, stratum_rank) in enumerate(ranked, start=1):
        selected.append(
            {
                "sample_id": rows[index]["sample_id"],
                "rank": rank,
                "selection_score": "" if score is None else round(float(score), 12),
                "selection_stratum": stratum,
                "stratum_rank": stratum_rank,
            }
        )
    return selected


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=["sample_id", "rank", "selection_score", "selection_stratum", "stratum_rank"],
        )
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("features", type=Path)
    parser.add_argument("--method", choices=("random", *METHOD_FEATURES), required=True)
    budget = parser.add_mutually_exclusive_group(required=True)
    budget.add_argument("--budget", type=int)
    budget.add_argument("--budget-fraction", type=float)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()

    rows = read_rows(args.features)
    if args.budget is not None:
        selected_budget = args.budget
    else:
        if not 0 < args.budget_fraction <= 1:
            raise ValueError("budget fraction must be in (0, 1]")
        selected_budget = max(1, math.ceil(len(rows) * args.budget_fraction))
    selected = select(rows, args.method, selected_budget, args.seed, args.alpha)
    write_csv(args.output, selected)

    if args.metadata:
        metadata = {
            "feature_file": str(args.features),
            "method": args.method,
            "pool_size": len(rows),
            "budget": selected_budget,
            "budget_fraction_actual": selected_budget / len(rows),
            "seed": args.seed if args.method == "random" else None,
            "atomic_failure_stratum_seed": ATOMIC_FAILURE_STRATUM_SEED,
            "alpha": args.alpha if args.method == "combined" else None,
            "missingness_policy": "proportional_atomic_failure_stratum_v1",
            "atomic_failure_pool_size": sum(atomic_failure(row) for row in rows),
            "atomic_failure_selected": sum(
                row["selection_stratum"] == "atomic_failure" for row in selected
            ),
        }
        args.metadata.parent.mkdir(parents=True, exist_ok=True)
        args.metadata.write_text(json.dumps(metadata, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
