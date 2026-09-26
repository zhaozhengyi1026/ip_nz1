#!/usr/bin/env python3
"""Build a label-blind replacement development pool excluding contaminated prompts."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path

try:
    from scripts.build_experiment_pools import choose_balanced_one_per_prompt, stable_key
except ModuleNotFoundError:  # Direct execution sets sys.path[0] to scripts/.
    from build_experiment_pools import choose_balanced_one_per_prompt, stable_key


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def build_replacement(
    manifest: list[dict[str, str]],
    contaminated: list[dict[str, str]],
    target: int,
    seed: int,
) -> tuple[list[dict[str, str]], dict[str, object]]:
    if target <= 0:
        raise ValueError("target must be positive")
    contaminated_prompts = {row["prompt_group"] for row in contaminated}
    development = [
        row
        for row in manifest
        if row["split"] == "development" and row["prompt_group"] not in contaminated_prompts
    ]
    prompt_order = sorted(
        {row["prompt_group"] for row in development},
        key=lambda prompt: stable_key(seed, "replacement-development", prompt),
    )
    chosen = choose_balanced_one_per_prompt(development, prompt_order, target, seed)
    rows = []
    for row in chosen:
        copied = dict(row)
        copied["split"] = "replacement_development"
        copied["selection_seed"] = str(seed)
        rows.append(copied)
    selected_prompts = {row["prompt_group"] for row in rows}
    if selected_prompts & contaminated_prompts:
        raise AssertionError("replacement pool overlaps contaminated prompt groups")
    summary = {
        "seed": seed,
        "target": target,
        "selected_rows": len(rows),
        "selected_unique_prompts": len(selected_prompts),
        "contaminated_prompt_groups_excluded": len(contaminated_prompts),
        "prompt_overlap_with_contaminated": 0,
        "generator_counts": dict(sorted(Counter(row["generator"] for row in rows).items())),
        "selection_used_human_labels": False,
    }
    return rows, summary


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--contaminated-manifest", type=Path, required=True)
    parser.add_argument("--target", type=int, default=400)
    parser.add_argument("--seed", type=int, default=17011)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()
    rows, summary = build_replacement(
        read_csv(args.manifest),
        read_csv(args.contaminated_manifest),
        args.target,
        args.seed,
    )
    write_csv(args.output, rows)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
