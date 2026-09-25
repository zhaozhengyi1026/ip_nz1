#!/usr/bin/env python3
"""Build prompt-disjoint EvalMuse development and generator-holdout partitions."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import statistics
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any


def stable_unit_interval(seed: int, prompt_group: str) -> float:
    digest = hashlib.sha256(f"{seed}\x1f{prompt_group}".encode("utf-8")).digest()
    return int.from_bytes(digest[:8], "big") / 2**64


def generator_from_path(path: str) -> str:
    parts = PurePosixPath(path.replace("\\", "/")).parts
    return parts[0] if len(parts) > 1 else "__missing__"


def sample_id(prompt_group: str, image_path: str) -> str:
    return hashlib.sha256(f"{prompt_group}\x1f{image_path}".encode("utf-8")).hexdigest()[:20]


def build_splits(
    rows: list[dict[str, Any]],
    holdout_generator: str,
    dev_prompt_fraction: float,
    seed: int,
) -> tuple[list[dict[str, object]], list[dict[str, object]], dict[str, object]]:
    if not 0 < dev_prompt_fraction < 1:
        raise ValueError("development prompt fraction must be in (0, 1)")
    generators = {generator_from_path(str(row.get("img_path", ""))) for row in rows}
    if holdout_generator not in generators:
        raise ValueError(f"unknown holdout generator: {holdout_generator}")

    visible = []
    labels = []
    split_counts = Counter()
    prompt_split: dict[str, str] = {}
    seen_ids = set()

    for row in rows:
        prompt_group = str(row.get("prompt_id") or row.get("prompt") or "")
        image_path = str(row.get("img_path", ""))
        if not prompt_group or not image_path:
            raise ValueError("every row must contain a prompt group and image path")
        generator = generator_from_path(image_path)
        base_split = (
            "development_prompts"
            if stable_unit_interval(seed, prompt_group) < dev_prompt_fraction
            else "test_prompts"
        )
        previous = prompt_split.setdefault(prompt_group, base_split)
        if previous != base_split:
            raise AssertionError("a prompt group received inconsistent split assignments")

        if base_split == "development_prompts" and generator == holdout_generator:
            split = "excluded_holdout_on_development_prompt"
        elif base_split == "development_prompts":
            split = "development"
        elif generator == holdout_generator:
            split = "test_heldout_generator"
        else:
            split = "test_seen_generators"

        identifier = sample_id(prompt_group, image_path)
        if identifier in seen_ids:
            raise ValueError("sample ID collision or duplicate prompt/image path")
        seen_ids.add(identifier)
        scores = row.get("total_score")
        if not isinstance(scores, list) or not scores:
            raise ValueError("every row must contain at least one total score")
        score_values = [float(value) for value in scores]
        raw_score = statistics.fmean(score_values)
        visible.append(
            {
                "sample_id": identifier,
                "prompt_group": prompt_group,
                "prompt": row.get("prompt", ""),
                "generator": generator,
                "img_path": image_path,
                "split": split,
            }
        )
        labels.append(
            {
                "sample_id": identifier,
                "human_score_raw_1_5": round(raw_score, 6),
                "human_score_01": round((raw_score - 1) / 4, 6),
                "human_rater_count": len(score_values),
            }
        )
        split_counts[split] += 1

    dev_prompts = {key for key, value in prompt_split.items() if value == "development_prompts"}
    test_prompts = set(prompt_split) - dev_prompts
    if dev_prompts & test_prompts:
        raise AssertionError("prompt leakage between development and test")
    summary = {
        "source_rows": len(rows),
        "source_prompt_groups": len(prompt_split),
        "seed": seed,
        "development_prompt_fraction_requested": dev_prompt_fraction,
        "development_prompt_groups": len(dev_prompts),
        "test_prompt_groups": len(test_prompts),
        "development_prompt_fraction_actual": len(dev_prompts) / len(prompt_split),
        "holdout_generator": holdout_generator,
        "split_rows": dict(sorted(split_counts.items())),
        "prompt_overlap_development_test": len(dev_prompts & test_prompts),
    }
    return visible, labels, summary


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("metadata", type=Path)
    parser.add_argument("--holdout-generator", required=True)
    parser.add_argument("--dev-prompt-fraction", type=float, default=0.2)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    args = parser.parse_args()

    rows = json.loads(args.metadata.read_text(encoding="utf-8"))
    if not isinstance(rows, list) or not rows:
        raise ValueError("metadata must be a non-empty JSON list")
    visible, labels, summary = build_splits(
        rows, args.holdout_generator, args.dev_prompt_fraction, args.seed
    )
    write_csv(args.manifest, visible)
    write_csv(args.labels, labels)
    args.summary.parent.mkdir(parents=True, exist_ok=True)
    args.summary.write_text(json.dumps(summary, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
