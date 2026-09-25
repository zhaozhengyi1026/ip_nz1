#!/usr/bin/env python3
"""Create label-blind, prompt-disjoint development and test experiment pools."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path


def stable_key(seed: int, *parts: str) -> str:
    return hashlib.sha256((str(seed) + "\x1f" + "\x1f".join(parts)).encode()).hexdigest()


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def choose_balanced_one_per_prompt(
    rows: list[dict[str, str]],
    prompt_order: list[str],
    target: int,
    seed: int,
) -> list[dict[str, str]]:
    by_prompt: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        by_prompt[row["prompt_group"]].append(row)
    generator_counts = Counter()
    chosen = []
    for prompt in prompt_order:
        candidates = by_prompt.get(prompt, [])
        if not candidates:
            continue
        candidates = sorted(
            candidates,
            key=lambda row: (
                generator_counts[row["generator"]],
                stable_key(seed, prompt, row["generator"], row["sample_id"]),
            ),
        )
        selected = candidates[0]
        chosen.append(selected)
        generator_counts[selected["generator"]] += 1
        if len(chosen) >= target:
            break
    if len(chosen) != target:
        raise ValueError(f"requested {target} rows but only selected {len(chosen)}")
    return chosen


def build_pools(
    manifest: list[dict[str, str]],
    labels: list[dict[str, str]],
    dev_size: int,
    seen_test_size: int,
    holdout_test_size: int,
    seed: int,
) -> tuple[list[dict[str, str]], list[dict[str, str]], dict[str, object]]:
    if min(dev_size, seen_test_size, holdout_test_size) <= 0:
        raise ValueError("all pool sizes must be positive")
    label_index = {row["sample_id"]: row for row in labels}
    if len(label_index) != len(labels):
        raise ValueError("hidden labels contain duplicate IDs")
    manifest_ids = {row["sample_id"] for row in manifest}
    if manifest_ids != set(label_index):
        raise ValueError("manifest and labels must contain identical IDs")

    dev_rows = [row for row in manifest if row["split"] == "development"]
    seen_rows = [row for row in manifest if row["split"] == "test_seen_generators"]
    heldout_rows = [row for row in manifest if row["split"] == "test_heldout_generator"]
    dev_prompts = sorted(
        {row["prompt_group"] for row in dev_rows}, key=lambda p: stable_key(seed, "dev", p)
    )
    heldout_prompts = sorted(
        {row["prompt_group"] for row in heldout_rows},
        key=lambda p: stable_key(seed, "holdout", p),
    )
    if len(heldout_prompts) < holdout_test_size:
        raise ValueError("not enough held-out-generator prompt groups")
    chosen_holdout_prompts = heldout_prompts[:holdout_test_size]

    development = choose_balanced_one_per_prompt(dev_rows, dev_prompts, dev_size, seed)
    holdout_by_prompt = defaultdict(list)
    for row in heldout_rows:
        holdout_by_prompt[row["prompt_group"]].append(row)
    heldout = [
        min(
            holdout_by_prompt[prompt],
            key=lambda row: stable_key(seed, "holdout-row", row["sample_id"]),
        )
        for prompt in chosen_holdout_prompts
    ]

    # First ensure a seen-generator counterpart for every held-out prompt.
    seen_prompt_set = {row["prompt_group"] for row in seen_rows}
    missing_pairs = set(chosen_holdout_prompts) - seen_prompt_set
    if missing_pairs:
        raise ValueError(f"{len(missing_pairs)} held-out prompts lack seen-generator counterparts")
    paired_seen = choose_balanced_one_per_prompt(
        seen_rows, chosen_holdout_prompts, holdout_test_size, seed + 1
    )
    used_prompts = set(chosen_holdout_prompts)
    remaining_prompts = sorted(
        seen_prompt_set - used_prompts, key=lambda p: stable_key(seed, "seen-extra", p)
    )
    extra_needed = seen_test_size - len(paired_seen)
    if extra_needed < 0:
        raise ValueError("seen test size must be at least holdout test size")
    extra_seen = (
        choose_balanced_one_per_prompt(seen_rows, remaining_prompts, extra_needed, seed + 2)
        if extra_needed
        else []
    )

    output_manifest = []
    for pool, rows in (
        ("development", development),
        ("test_seen_generators", paired_seen + extra_seen),
        ("test_heldout_generator", heldout),
    ):
        for row in rows:
            copied = dict(row)
            copied["experiment_pool"] = pool
            copied["paired_holdout_prompt"] = str(
                row["prompt_group"] in set(chosen_holdout_prompts)
            ).lower()
            output_manifest.append(copied)
    output_labels = [label_index[row["sample_id"]] for row in output_manifest]

    pool_counts = Counter(row["experiment_pool"] for row in output_manifest)
    generator_counts = defaultdict(Counter)
    for row in output_manifest:
        generator_counts[row["experiment_pool"]][row["generator"]] += 1
    dev_output_prompts = {
        row["prompt_group"] for row in output_manifest if row["experiment_pool"] == "development"
    }
    test_output_prompts = {
        row["prompt_group"] for row in output_manifest if row["experiment_pool"].startswith("test_")
    }
    summary = {
        "seed": seed,
        "pool_counts": dict(sorted(pool_counts.items())),
        "generator_counts": {
            pool: dict(sorted(counts.items())) for pool, counts in sorted(generator_counts.items())
        },
        "development_unique_prompts": len(dev_output_prompts),
        "test_unique_prompts": len(test_output_prompts),
        "development_test_prompt_overlap": len(dev_output_prompts & test_output_prompts),
        "heldout_paired_prompt_count": len(chosen_holdout_prompts),
        "selected_total": len(output_manifest),
    }
    return output_manifest, output_labels, summary


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--dev-size", type=int, default=400)
    parser.add_argument("--seen-test-size", type=int, default=2000)
    parser.add_argument("--holdout-test-size", type=int, default=600)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--output-manifest", type=Path, required=True)
    parser.add_argument("--output-labels", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()

    output_manifest, output_labels, summary = build_pools(
        read_csv(args.manifest),
        read_csv(args.labels),
        args.dev_size,
        args.seen_test_size,
        args.holdout_test_size,
        args.seed,
    )
    write_csv(args.output_manifest, output_manifest)
    write_csv(args.output_labels, output_labels)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
