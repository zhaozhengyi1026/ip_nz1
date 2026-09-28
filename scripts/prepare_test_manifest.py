#!/usr/bin/env python3
"""Freeze the label-free formal test manifest from the combined experiment pool."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path


FORBIDDEN = {"human_score_raw_1_5", "human_score_01", "human_rater_count", "label", "error"}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def prepare(
    source: Path, output: Path, summary_path: Path,
    expected_rows: int = 2600, expected_prompts: int = 2000,
) -> dict[str, object]:
    with source.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = list(reader.fieldnames or [])
        leaked = sorted(set(fields) & FORBIDDEN)
        if leaked:
            raise ValueError(f"source manifest contains forbidden label fields: {leaked}")
        rows = [row for row in reader if row.get("experiment_pool") != "development"]
    if len(rows) != expected_rows:
        raise ValueError(f"formal test has {len(rows)} rows; expected {expected_rows}")
    ids = [row["sample_id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("formal test sample_id values must be unique")
    groups: dict[str, str] = {}
    for row in rows:
        group, prompt = row["prompt_group"], row["prompt"]
        if group in groups and groups[group] != prompt:
            raise ValueError(f"prompt_group {group} maps to multiple prompt strings")
        groups[group] = prompt
    if len(groups) != expected_prompts:
        raise ValueError(f"formal test has {len(groups)} prompts; expected {expected_prompts}")
    pools = Counter(row["experiment_pool"] for row in rows)
    if set(pools) != {"test_seen_generators", "test_heldout_generator"}:
        raise ValueError(f"unexpected formal-test pools: {sorted(pools)}")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator="\n")
        writer.writeheader(); writer.writerows(rows)
    summary = {
        "schema_version": 1,
        "source_sha256": sha256(source),
        "output_sha256": sha256(output),
        "rows": len(rows),
        "unique_prompt_groups": len(groups),
        "pool_counts": dict(sorted(pools.items())),
        "generator_counts": dict(sorted(Counter(row["generator"] for row in rows).items())),
        "human_labels_read": False,
    }
    summary_path.parent.mkdir(parents=True, exist_ok=True)
    summary_path.write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, default=2600)
    parser.add_argument("--expected-prompts", type=int, default=2000)
    args = parser.parse_args()
    result = prepare(
        args.source, args.output, args.summary,
        expected_rows=args.expected_rows, expected_prompts=args.expected_prompts,
    )
    print(f"wrote {args.output}: {result['rows']} rows, {result['unique_prompt_groups']} prompts")


if __name__ == "__main__":
    main()
