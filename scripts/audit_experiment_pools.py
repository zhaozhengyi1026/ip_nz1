#!/usr/bin/env python3
"""Post-freeze audit of experiment-pool labels; never used for selection."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import Counter, defaultdict
from pathlib import Path


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = math.floor(position)
    upper = math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def describe(values: list[float]) -> dict[str, float | int]:
    return {
        "n": len(values),
        "mean": statistics.fmean(values),
        "sample_std": statistics.stdev(values) if len(values) > 1 else 0.0,
        "min": min(values),
        "q25": quantile(values, 0.25),
        "median": quantile(values, 0.5),
        "q75": quantile(values, 0.75),
        "max": max(values),
    }


def audit_pools(
    manifest: list[dict[str, str]], labels: list[dict[str, str]]
) -> dict[str, object]:
    label_index = {row["sample_id"]: row for row in labels}
    if len(label_index) != len(labels):
        raise ValueError("labels contain duplicate sample IDs")
    if {row["sample_id"] for row in manifest} != set(label_index):
        raise ValueError("manifest and labels must contain identical IDs")
    by_pool = defaultdict(list)
    by_pool_generator = defaultdict(list)
    rater_counts = defaultdict(Counter)
    paired = defaultdict(dict)

    for row in manifest:
        label = label_index[row["sample_id"]]
        score = float(label["human_score_01"])
        pool = row["experiment_pool"]
        by_pool[pool].append(score)
        by_pool_generator[(pool, row["generator"])].append(score)
        rater_counts[pool][int(label["human_rater_count"])] += 1
        if row.get("paired_holdout_prompt") == "true" and pool.startswith("test_"):
            paired[row["prompt_group"]][pool] = score

    complete_pairs = [
        values
        for values in paired.values()
        if {"test_seen_generators", "test_heldout_generator"} <= set(values)
    ]
    pair_differences = [
        values["test_heldout_generator"] - values["test_seen_generators"]
        for values in complete_pairs
    ]
    return {
        "note": "Post-freeze audit only. Human labels were not used to select samples.",
        "pool_score_01": {pool: describe(values) for pool, values in sorted(by_pool.items())},
        "pool_rater_counts": {
            pool: dict(sorted(counts.items())) for pool, counts in sorted(rater_counts.items())
        },
        "pool_generator_score_01": {
            f"{pool}/{generator}": describe(values)
            for (pool, generator), values in sorted(by_pool_generator.items())
        },
        "complete_prompt_matched_holdout_pairs": len(complete_pairs),
        "holdout_minus_seen_human_score_01": describe(pair_differences),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    report = audit_pools(read_csv(args.manifest), read_csv(args.labels))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
