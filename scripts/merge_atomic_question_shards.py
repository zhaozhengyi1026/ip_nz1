#!/usr/bin/env python3
"""Merge disjoint schema-v9 question shards in frozen-manifest prompt order."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any


STATIC_FIELDS = (
    "schema_version", "pipeline", "model_id", "revision", "dtype", "device",
    "python_version", "torch_version", "transformers_version", "claim_system_prompt",
    "claim_repair_system_prompt", "question_system_prompt",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def unique_manifest_prompts(path: Path) -> list[tuple[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    prompts: dict[str, str] = {}
    for row in rows:
        group, prompt = row.get("prompt_group", ""), row.get("prompt", "")
        if not group or not prompt:
            raise ValueError("manifest contains an empty prompt_group or prompt")
        if group in prompts and prompts[group] != prompt:
            raise ValueError(f"prompt_group {group} maps to multiple prompts")
        prompts.setdefault(group, prompt)
    if not prompts:
        raise ValueError("manifest has no prompts")
    return list(prompts.items())


def merge_shards(manifest_path: Path, shard_paths: list[Path]) -> dict[str, Any]:
    if not shard_paths:
        raise ValueError("at least one shard is required")
    shards = [json.loads(path.read_text(encoding="utf-8")) for path in shard_paths]
    first = shards[0]
    if first.get("schema_version") != 9:
        raise ValueError("question shard schema_version must be 9")
    for shard_index, shard in enumerate(shards):
        for field in STATIC_FIELDS:
            if shard.get(field) != first.get(field):
                raise ValueError(f"shard {shard_index} differs on {field}")
        if not isinstance(shard.get("records"), list) or not isinstance(shard.get("failures"), list):
            raise ValueError(f"shard {shard_index} records/failures must be lists")
    items: dict[str, tuple[str, dict[str, Any]]] = {}
    for shard_index, shard in enumerate(shards):
        for kind in ("records", "failures"):
            for item in shard[kind]:
                group = item.get("prompt_group") if isinstance(item, dict) else None
                if not isinstance(group, str) or not group:
                    raise ValueError(f"shard {shard_index} has invalid {kind} item")
                if group in items:
                    raise ValueError(f"duplicate prompt_group across shards: {group}")
                items[group] = (kind, item)
    manifest = unique_manifest_prompts(manifest_path)
    manifest_groups = {group for group, _ in manifest}
    if set(items) != manifest_groups:
        missing = sorted(manifest_groups - set(items))
        extra = sorted(set(items) - manifest_groups)
        raise ValueError(f"shards do not exactly cover manifest prompts: missing={missing}, extra={extra}")
    records: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for group, prompt in manifest:
        kind, item = items[group]
        if item.get("prompt") != prompt:
            raise ValueError(f"prompt differs from manifest for group {group}")
        (records if kind == "records" else failures).append(item)
    output = {field: first.get(field) for field in STATIC_FIELDS}
    output.update({
        "load_seconds": sum(float(shard.get("load_seconds", 0)) for shard in shards),
        "inference_peak_memory_bytes": max(int(shard.get("inference_peak_memory_bytes", 0)) for shard in shards),
        "determinism_repeat": None,
        "records": records,
        "failures": failures,
        "shard_lineage": [
            {
                "path": path.name,
                "sha256": sha256(path),
                "records": len(shard["records"]),
                "failures": len(shard["failures"]),
                "determinism_repeat": shard.get("determinism_repeat"),
            }
            for path, shard in zip(shard_paths, shards)
        ],
    })
    return output


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--shard", type=Path, action="append", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    artifact = merge_shards(args.manifest, args.shard)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}: {len(artifact['records'])} records + {len(artifact['failures'])} failures")


if __name__ == "__main__":
    main()
