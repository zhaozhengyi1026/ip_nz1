#!/usr/bin/env python3
"""Validate an atomic-claim artifact and build a manifest for failed prompts only."""

from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from scripts.atomic_claims import source_coverage, validate_claims, validate_questions
except ModuleNotFoundError:  # Direct execution sets sys.path[0] to scripts/.
    from atomic_claims import source_coverage, validate_claims, validate_questions


def read_manifest(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fieldnames = reader.fieldnames or []
    required = {"prompt_group", "prompt"}
    if not rows or not required.issubset(fieldnames):
        raise ValueError(f"manifest must be non-empty and contain {sorted(required)}")
    prompts_by_group: dict[str, str] = {}
    for row in rows:
        group = row["prompt_group"]
        prompt = row["prompt"]
        if not group:
            raise ValueError("manifest contains an empty prompt_group")
        previous = prompts_by_group.setdefault(group, prompt)
        if previous != prompt:
            raise ValueError(f"manifest has conflicting prompts for group {group}")
    return fieldnames, rows


def validate_artifact(
    manifest_rows: list[dict[str, str]], artifact: dict[str, Any]
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    if artifact.get("schema_version") != 9:
        raise ValueError("artifact schema_version must be 9")
    records = artifact.get("records")
    failures = artifact.get("failures")
    if not isinstance(records, list) or not isinstance(failures, list):
        raise ValueError("artifact records and failures must be lists")

    manifest_by_group: dict[str, dict[str, str]] = {}
    for row in manifest_rows:
        group = row["prompt_group"]
        prompt = row["prompt"]
        if group in manifest_by_group and manifest_by_group[group]["prompt"] != prompt:
            raise ValueError(f"manifest has conflicting prompts for group {group}")
        manifest_by_group.setdefault(group, row)
    items = records + failures
    item_groups = [item.get("prompt_group") for item in items]
    duplicates = sorted(group for group, count in Counter(item_groups).items() if count > 1)
    if duplicates:
        raise ValueError(f"artifact has duplicate prompt_group values: {duplicates}")
    if set(item_groups) != set(manifest_by_group):
        missing = sorted(set(manifest_by_group) - set(item_groups))
        extra = sorted(set(item_groups) - set(manifest_by_group))
        raise ValueError(f"artifact/manifest group mismatch: missing={missing}, extra={extra}")
    for item in items:
        group = item["prompt_group"]
        if item.get("prompt") != manifest_by_group[group]["prompt"]:
            raise ValueError(f"prompt mismatch for group {group}")

    claim_count = 0
    valid_claim_count = 0
    question_count = 0
    coverage_values: list[float] = []
    for record in records:
        prompt = record["prompt"]
        serialized_claims = record.get("claims")
        if not isinstance(serialized_claims, list):
            raise ValueError(f"claims are not a list for group {record['prompt_group']}")
        claim_keys = {
            "id", "source_text", "claim", "answer", "type",
            "visually_verifiable", "invalid_reason",
        }
        claims = validate_claims(
            prompt,
            {"claims": [{key: item[key] for key in claim_keys} for item in serialized_claims]},
        )
        if claims != serialized_claims:
            raise ValueError(f"serialized claims mismatch for group {record['prompt_group']}")
        serialized_questions = record.get("questions")
        if not isinstance(serialized_questions, list):
            raise ValueError(f"questions are not a list for group {record['prompt_group']}")
        questions = validate_questions(
            {
                "questions": [
                    {"claim_id": item["claim_id"], "question": item["question"]}
                    for item in serialized_questions
                ]
            },
            claims,
        )
        if questions != serialized_questions:
            raise ValueError(f"serialized questions mismatch for group {record['prompt_group']}")
        calculated_coverage = source_coverage(prompt, claims)
        if record.get("source_coverage") != calculated_coverage:
            raise ValueError(f"source coverage mismatch for group {record['prompt_group']}")
        claim_count += len(claims)
        valid_claim_count += sum(claim["visually_verifiable"] for claim in claims)
        question_count += len(questions)
        coverage_values.append(calculated_coverage["meaningful_character_coverage"])

    failure_groups = {item["prompt_group"] for item in failures}
    retry_rows = [
        row for group, row in manifest_by_group.items() if group in failure_groups
    ]
    report = {
        "schema_version": 1,
        "source_artifact_schema_version": artifact["schema_version"],
        "manifest_rows": len(manifest_rows),
        "manifest_prompt_groups": len(manifest_by_group),
        "record_count": len(records),
        "failure_count": len(failures),
        "covered_prompt_groups": len(items),
        "claim_count": claim_count,
        "valid_claim_count": valid_claim_count,
        "question_count": question_count,
        "question_count_matches_valid_claim_count": question_count == valid_claim_count,
        "mean_meaningful_character_coverage": (
            sum(coverage_values) / len(coverage_values) if coverage_values else None
        ),
        "minimum_meaningful_character_coverage": min(coverage_values) if coverage_values else None,
        "failure_stage_counts": dict(Counter(item.get("stage", "untyped") for item in failures)),
        "retry_prompt_groups": [row["prompt_group"] for row in retry_rows],
    }
    if question_count != valid_claim_count:
        raise ValueError("question count does not match valid claim count")
    return retry_rows, report


def write_csv(path: Path, fieldnames: list[str], rows: list[dict[str, str]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--retry-manifest", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()

    fieldnames, manifest_rows = read_manifest(args.manifest)
    artifact = json.loads(args.artifact.read_text(encoding="utf-8"))
    retry_rows, report = validate_artifact(manifest_rows, artifact)
    write_csv(args.retry_manifest, fieldnames, retry_rows)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(
        f"validated {report['covered_prompt_groups']} groups: "
        f"records={report['record_count']}, failures={report['failure_count']}"
    )


if __name__ == "__main__":
    main()
