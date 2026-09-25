#!/usr/bin/env python3
"""Audit EvalMuse metadata and optionally build a deterministic pilot manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import random
import statistics
from collections import Counter, defaultdict
from pathlib import Path, PurePosixPath
from typing import Any


REQUIRED_FIELDS = {
    "prompt_id",
    "prompt",
    "img_path",
    "total_score",
    "element_score",
}


def generator_from_path(value: str) -> str:
    parts = PurePosixPath(value.replace("\\", "/")).parts
    return parts[0] if len(parts) > 1 else "__missing__"


def finite_numbers(value: Any) -> list[float]:
    if not isinstance(value, list):
        return []
    result = []
    for item in value:
        if isinstance(item, (int, float)) and not isinstance(item, bool):
            number = float(item)
            if math.isfinite(number):
                result.append(number)
    return result


def stable_hash(*parts: str) -> str:
    payload = "\x1f".join(parts).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def audit(rows: list[dict[str, Any]]) -> dict[str, Any]:
    missing_fields = Counter()
    generators = Counter()
    prompt_counts = Counter()
    score_lengths = Counter()
    element_counts = Counter()
    invalid_scores = 0
    prompt_generator_counts = Counter()
    all_scores: list[float] = []
    per_generator_scores: dict[str, list[float]] = defaultdict(list)

    for row in rows:
        for field in REQUIRED_FIELDS:
            if field not in row:
                missing_fields[field] += 1

        prompt_id = str(row.get("prompt_id", ""))
        prompt = str(row.get("prompt", ""))
        image_path = str(row.get("img_path", ""))
        generator = generator_from_path(image_path)
        generators[generator] += 1
        prompt_counts[prompt_id or prompt] += 1
        prompt_generator_counts[(prompt_id or prompt, generator)] += 1

        scores = finite_numbers(row.get("total_score"))
        score_lengths[len(scores)] += 1
        if scores:
            mean_score = statistics.fmean(scores)
            all_scores.append(mean_score)
            per_generator_scores[generator].append(mean_score)
        else:
            invalid_scores += 1

        elements = row.get("element_score")
        element_counts[len(elements) if isinstance(elements, dict) else -1] += 1

    repeated_pairs = sum(
        count - 1 for count in prompt_generator_counts.values() if count > 1
    )
    generator_summary = {}
    for name, count in sorted(generators.items()):
        values = per_generator_scores[name]
        generator_summary[name] = {
            "rows": count,
            "mean_human_total_score": round(statistics.fmean(values), 6) if values else None,
            "min_human_total_score": min(values) if values else None,
            "max_human_total_score": max(values) if values else None,
        }

    return {
        "rows": len(rows),
        "unique_prompt_groups": len(prompt_counts),
        "generator_count": len(generators),
        "generators": generator_summary,
        "rows_per_prompt_group": dict(sorted(Counter(prompt_counts.values()).items())),
        "human_score_rater_count": dict(sorted(score_lengths.items())),
        "element_count_distribution": dict(sorted(element_counts.items())),
        "overall_human_score": {
            "mean": round(statistics.fmean(all_scores), 6) if all_scores else None,
            "min": min(all_scores) if all_scores else None,
            "max": max(all_scores) if all_scores else None,
        },
        "missing_required_fields": dict(sorted(missing_fields.items())),
        "rows_without_valid_total_score": invalid_scores,
        "additional_images_within_prompt_generator_groups": repeated_pairs,
    }


def build_pilot(
    rows: list[dict[str, Any]],
    size: int,
    seed: int,
    holdout_generator: str | None,
    max_per_prompt: int,
) -> list[dict[str, Any]]:
    """Sample prompt groups, then rows, without allowing prompt leakage."""
    eligible = []
    for row in rows:
        scores = finite_numbers(row.get("total_score"))
        image_path = str(row.get("img_path", ""))
        generator = generator_from_path(image_path)
        if not scores or not image_path:
            continue
        if holdout_generator and generator == holdout_generator:
            continue
        eligible.append(row)

    groups: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in eligible:
        group = str(row.get("prompt_id") or row.get("prompt"))
        groups[group].append(row)

    rng = random.Random(seed)
    group_ids = sorted(groups)
    rng.shuffle(group_ids)
    candidates_by_group = {}
    for group_id in group_ids:
        candidates_by_group[group_id] = sorted(
            groups[group_id],
            key=lambda row: (
                stable_hash(str(seed), group_id, str(row.get("img_path", ""))),
                str(row.get("img_path", "")),
            ),
        )[:max_per_prompt]

    # Round-robin across prompt groups. This maximizes the number of independent
    # prompt clusters before taking a second image from any prompt.
    chosen: list[dict[str, Any]] = []
    for within_group_index in range(max_per_prompt):
        for group_id in group_ids:
            candidates = candidates_by_group[group_id]
            if within_group_index >= len(candidates):
                continue
            row = candidates[within_group_index]
            scores = finite_numbers(row.get("total_score"))
            chosen.append(
                {
                    "sample_id": stable_hash(group_id, str(row["img_path"]))[:20],
                    "prompt_group": group_id,
                    "prompt": row.get("prompt", ""),
                    "generator": generator_from_path(str(row["img_path"])),
                    "img_path": row["img_path"],
                    "human_score_raw_1_5": round(statistics.fmean(scores), 6),
                    "human_score_01": round((statistics.fmean(scores) - 1.0) / 4.0, 6),
                    "human_rater_count": len(scores),
                    "split": "pilot_development",
                }
            )
            if len(chosen) >= size:
                return chosen
    return chosen


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = list(rows[0]) if rows else []
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def split_blind_manifest(
    rows: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    visible_fields = (
        "sample_id",
        "prompt_group",
        "prompt",
        "generator",
        "img_path",
        "split",
    )
    label_fields = (
        "sample_id",
        "human_score_raw_1_5",
        "human_score_01",
        "human_rater_count",
    )
    visible = [{key: row[key] for key in visible_fields} for row in rows]
    labels = [{key: row[key] for key in label_fields} for row in rows]
    return visible, labels


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("metadata", type=Path)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--pilot-manifest", type=Path)
    parser.add_argument("--pilot-labels", type=Path)
    parser.add_argument("--pilot-size", type=int, default=400)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--holdout-generator")
    parser.add_argument("--max-per-prompt", type=int, default=2)
    args = parser.parse_args()

    with args.metadata.open("r", encoding="utf-8") as handle:
        rows = json.load(handle)
    if not isinstance(rows, list) or any(not isinstance(row, dict) for row in rows):
        raise ValueError("metadata must be a JSON list of objects")

    report = audit(rows)
    report["source"] = str(args.metadata)
    report["source_sha256"] = hashlib.sha256(args.metadata.read_bytes()).hexdigest()
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False), encoding="utf-8")

    if args.pilot_manifest:
        if args.pilot_size <= 0:
            raise ValueError("pilot size must be positive")
        if args.max_per_prompt <= 0:
            raise ValueError("max per prompt must be positive")
        pilot = build_pilot(
            rows,
            args.pilot_size,
            args.seed,
            args.holdout_generator,
            args.max_per_prompt,
        )
        visible, labels = split_blind_manifest(pilot)
        write_csv(args.pilot_manifest, visible)
        if args.pilot_labels:
            write_csv(args.pilot_labels, labels)
    elif args.pilot_labels:
        raise ValueError("--pilot-labels requires --pilot-manifest")


if __name__ == "__main__":
    main()
