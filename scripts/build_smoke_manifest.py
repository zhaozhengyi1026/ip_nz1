#!/usr/bin/env python3
"""Build a deterministic 10-image smoke manifest from frozen experiment IDs."""

from __future__ import annotations

import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path


def stable_key(seed: int, *parts: str) -> str:
    return hashlib.sha256((str(seed) + "\x1f" + "\x1f".join(parts)).encode()).hexdigest()


def build_smoke(rows: list[dict[str, str]], seed: int = 6910) -> list[dict[str, str]]:
    development = [row for row in rows if row["experiment_pool"] == "development"]
    paired = defaultdict(dict)
    for row in rows:
        if row.get("paired_holdout_prompt") == "true" and row["experiment_pool"].startswith("test_"):
            paired[row["prompt_group"]][row["experiment_pool"]] = row
    complete_prompts = [
        prompt
        for prompt, values in paired.items()
        if {"test_seen_generators", "test_heldout_generator"} <= set(values)
    ]
    complete_prompts.sort(key=lambda prompt: stable_key(seed, "pair", prompt))
    if len(complete_prompts) < 3:
        raise ValueError("at least three complete seen/holdout pairs are required")
    selected = []
    for prompt in complete_prompts[:3]:
        selected.append(dict(paired[prompt]["test_seen_generators"]))
        selected.append(dict(paired[prompt]["test_heldout_generator"]))

    # Four development examples with distinct generators where possible.
    dev_order = sorted(
        development, key=lambda row: stable_key(seed, "development", row["sample_id"])
    )
    used_generators = set()
    for row in dev_order:
        if row["generator"] in used_generators:
            continue
        selected.append(dict(row))
        used_generators.add(row["generator"])
        if len(selected) == 10:
            break
    if len(selected) != 10:
        raise ValueError("could not construct a 10-image smoke manifest")
    for index, row in enumerate(selected, start=1):
        row["smoke_order"] = str(index)
        row["smoke_role"] = (
            "paired_transfer" if row["experiment_pool"].startswith("test_") else "development_sanity"
        )
    return selected


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    with args.manifest.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    selected = build_smoke(rows, args.seed)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(selected[0]))
        writer.writeheader()
        writer.writerows(selected)


if __name__ == "__main__":
    main()
