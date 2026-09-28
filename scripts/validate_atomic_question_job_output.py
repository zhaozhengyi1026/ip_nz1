#!/usr/bin/env python3
"""Validate prompt coverage of one schema-v9 atomic-question job artifact."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from typing import Any


def expected_prompts(
    manifest_path: Path, offset: int = 0, limit: int | None = None,
) -> list[tuple[str, str]]:
    if offset < 0 or (limit is not None and limit <= 0):
        raise ValueError("offset must be non-negative and limit must be positive")
    with manifest_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or not {"prompt_group", "prompt"} <= set(rows[0]):
        raise ValueError("manifest must contain prompt_group and prompt")
    prompts: dict[str, str] = {}
    for row in rows:
        group, prompt = row["prompt_group"], row["prompt"]
        if not group:
            raise ValueError("manifest contains an empty prompt_group")
        if group in prompts and prompts[group] != prompt:
            raise ValueError(f"conflicting prompt text for group {group}")
        prompts.setdefault(group, prompt)
    ordered = list(prompts.items())
    return ordered[offset:] if limit is None else ordered[offset: offset + limit]


def validate(
    manifest_path: Path, artifact_path: Path, offset: int = 0,
    limit: int | None = None,
) -> dict[str, Any]:
    expected = expected_prompts(manifest_path, offset, limit)
    artifact = json.loads(artifact_path.read_text(encoding="utf-8"))
    if artifact.get("schema_version") != 9:
        raise ValueError("artifact schema_version must be 9")
    records, failures = artifact.get("records"), artifact.get("failures")
    if not isinstance(records, list) or not isinstance(failures, list):
        raise ValueError("artifact records and failures must be lists")
    items = records + failures
    groups = [item.get("prompt_group") for item in items]
    if any(not isinstance(group, str) or not group for group in groups):
        raise ValueError("artifact contains an invalid prompt_group")
    if len(groups) != len(set(groups)):
        raise ValueError("artifact contains duplicate prompt_group values")
    expected_map = dict(expected)
    if set(groups) != set(expected_map):
        missing = sorted(set(expected_map) - set(groups))
        extra = sorted(set(groups) - set(expected_map))
        raise ValueError(f"artifact prompt coverage mismatch: missing={missing}, extra={extra}")
    for item in items:
        group = item["prompt_group"]
        if item.get("prompt") != expected_map[group]:
            raise ValueError(f"artifact prompt mismatch for group {group}")
    return {
        "valid": True,
        "expected_prompt_groups": len(expected),
        "records": len(records),
        "failures": len(failures),
        "offset": offset,
        "limit": limit,
        "human_labels_read": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--offset", type=int, default=0)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    result = validate(args.manifest, args.artifact, args.offset, args.limit)
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
