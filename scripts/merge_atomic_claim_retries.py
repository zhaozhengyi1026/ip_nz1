#!/usr/bin/env python3
"""Merge ordered retry artifacts into a schema-v9 atomic-claim artifact."""

from __future__ import annotations

import argparse
import hashlib
import json
from copy import deepcopy
from pathlib import Path
from typing import Any


def item_index(artifact: dict[str, Any]) -> dict[str, tuple[str, dict[str, Any]]]:
    indexed: dict[str, tuple[str, dict[str, Any]]] = {}
    for section in ("records", "failures"):
        items = artifact.get(section)
        if not isinstance(items, list):
            raise ValueError(f"artifact {section} must be a list")
        for item in items:
            group = item.get("prompt_group")
            if not isinstance(group, str) or not group:
                raise ValueError(f"artifact {section} item has no prompt_group")
            if group in indexed:
                raise ValueError(f"duplicate prompt_group in artifact: {group}")
            indexed[group] = (section, item)
    return indexed


def merge_artifacts(
    base: dict[str, Any], retries: list[tuple[str, str, dict[str, Any]]]
) -> dict[str, Any]:
    if base.get("schema_version") != 9:
        raise ValueError("base artifact schema_version must be 9")
    base_index = item_index(base)
    order = list(base_index)
    current = dict(base_index)
    lineage: list[dict[str, Any]] = []

    for name, sha256, retry in retries:
        if retry.get("schema_version") != 9:
            raise ValueError(f"retry artifact schema_version must be 9: {name}")
        for key in ("pipeline", "model_id", "revision"):
            if retry.get(key) != base.get(key):
                raise ValueError(f"retry {key} differs from base: {name}")
        retry_index = item_index(retry)
        current_failures = {group for group, (section, _) in current.items() if section == "failures"}
        if not set(retry_index).issubset(current_failures):
            invalid = sorted(set(retry_index) - current_failures)
            raise ValueError(f"retry contains groups that are not current failures: {invalid}")
        for group, replacement in retry_index.items():
            if replacement[1].get("prompt") != current[group][1].get("prompt"):
                raise ValueError(f"retry prompt differs for group {group}")
            current[group] = replacement
        lineage.append(
            {
                "artifact": name,
                "sha256": sha256,
                "attempted_groups": len(retry_index),
                "records": len(retry.get("records", [])),
                "failures": len(retry.get("failures", [])),
            }
        )

    merged = deepcopy(base)
    merged["records"] = [current[group][1] for group in order if current[group][0] == "records"]
    merged["failures"] = [current[group][1] for group in order if current[group][0] == "failures"]
    merged["retry_lineage"] = lineage
    return merged


def load_with_hash(path: Path) -> tuple[str, str, dict[str, Any]]:
    content = path.read_bytes()
    return path.name, hashlib.sha256(content).hexdigest(), json.loads(content)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--base", type=Path, required=True)
    parser.add_argument("--retry", type=Path, action="append", default=[])
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base = json.loads(args.base.read_text(encoding="utf-8"))
    merged = merge_artifacts(base, [load_with_hash(path) for path in args.retry])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(merged, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}: records={len(merged['records'])}, failures={len(merged['failures'])}")


if __name__ == "__main__":
    main()
