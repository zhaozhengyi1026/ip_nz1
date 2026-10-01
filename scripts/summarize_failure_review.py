#!/usr/bin/env python3
"""Validate private failure-review annotations and emit aggregate summaries."""

from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable

try:
    from .build_failure_review_ui import CATEGORIES
except ImportError:
    from build_failure_review_ui import CATEGORIES


REQUIRED_FIELDS = {
    "review_order", "sample_id", "stratum", "experiment_pool", "generator",
    "reviewer_id", "primary_category", "secondary_categories", "severity",
    "locality", "pixel_verifiable", "blind_visual_note", "revealed_mechanistic_note",
    "reference_score_questionable",
}
ALLOWED = {
    "primary_category": set(CATEGORIES),
    "severity": {"minor", "material", "catastrophic", "not_applicable"},
    "locality": {"local", "distributed", "global", "not_applicable"},
    "pixel_verifiable": {"yes", "no", "uncertain", "not_applicable"},
    "reference_score_questionable": {"yes", "no", "uncertain"},
}


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def validate(reference_path: Path, annotation_path: Path) -> list[dict[str, str]]:
    reference, annotations = read_csv(reference_path), read_csv(annotation_path)
    if not reference:
        raise ValueError("reference review manifest is empty")
    if not annotations:
        raise ValueError("annotation file is empty")
    missing = REQUIRED_FIELDS - set(annotations[0])
    if missing:
        raise ValueError(f"annotation fields missing: {sorted(missing)}")
    reference_by_id = {row["sample_id"]: row for row in reference}
    annotation_by_id = {row["sample_id"]: row for row in annotations}
    if len(reference_by_id) != len(reference) or len(annotation_by_id) != len(annotations):
        raise ValueError("duplicate sample IDs in reference or annotations")
    if set(annotation_by_id) != set(reference_by_id):
        missing_ids = len(set(reference_by_id) - set(annotation_by_id))
        extra_ids = len(set(annotation_by_id) - set(reference_by_id))
        raise ValueError(f"annotation coverage mismatch: missing={missing_ids}, extra={extra_ids}")
    reviewer_ids = {row["reviewer_id"].strip() for row in annotations}
    if "" in reviewer_ids or len(reviewer_ids) != 1:
        raise ValueError("each annotation file must contain one non-empty reviewer_id")
    for sample_id, row in annotation_by_id.items():
        expected = reference_by_id[sample_id]
        for field in ("review_order", "stratum", "experiment_pool", "generator"):
            if row[field] != expected[field]:
                raise ValueError(f"reference metadata mismatch for {sample_id}: {field}")
        for field, allowed in ALLOWED.items():
            if row[field] not in allowed:
                raise ValueError(f"invalid {field} for {sample_id}: {row[field]!r}")
        secondaries = [value for value in row["secondary_categories"].split("|") if value]
        if len(secondaries) != len(set(secondaries)) or not set(secondaries) <= set(CATEGORIES):
            raise ValueError(f"invalid secondary_categories for {sample_id}")
        is_no_failure = row["primary_category"] == "no_clear_failure"
        auxiliary = (row["severity"], row["locality"], row["pixel_verifiable"])
        if is_no_failure and (secondaries or auxiliary != ("not_applicable",) * 3):
            raise ValueError(f"no_clear_failure must use empty secondaries and not_applicable fields for {sample_id}")
        if not is_no_failure and "not_applicable" in auxiliary:
            raise ValueError(f"not_applicable is only valid with no_clear_failure for {sample_id}")
    return sorted(annotations, key=lambda row: int(row["review_order"]))


def cross_counts(rows: Iterable[dict[str, str]], row_key: str, value_key: str) -> dict:
    result: dict[str, Counter] = defaultdict(Counter)
    for row in rows:
        result[row[row_key]][row[value_key]] += 1
    return {key: dict(sorted(values.items())) for key, values in sorted(result.items())}


def cohen_kappa(a: list[str], b: list[str], labels: list[str], weights: str | None = None) -> float | None:
    if len(a) != len(b) or not a:
        return None
    index = {label: i for i, label in enumerate(labels)}
    if any(value not in index for value in a + b):
        raise ValueError("kappa input contains an unknown label")
    n, k = len(a), len(labels)
    observed = [[0] * k for _ in range(k)]
    for left, right in zip(a, b):
        observed[index[left]][index[right]] += 1
    left_counts = [sum(row) for row in observed]
    right_counts = [sum(observed[i][j] for i in range(k)) for j in range(k)]
    def weight(i: int, j: int) -> float:
        if weights == "linear":
            return abs(i-j) / (k-1) if k > 1 else 0
        return 0 if i == j else 1
    obs_disagreement = sum(weight(i,j)*observed[i][j] for i in range(k) for j in range(k)) / n
    exp_disagreement = sum(weight(i,j)*left_counts[i]*right_counts[j] for i in range(k) for j in range(k)) / (n*n)
    return 1 - obs_disagreement/exp_disagreement if exp_disagreement else (1.0 if obs_disagreement == 0 else None)


def summarize(reference_path: Path, annotation_paths: list[Path]) -> dict:
    reviews = [validate(reference_path, path) for path in annotation_paths]
    per_reviewer = []
    for rows in reviews:
        reviewer = rows[0]["reviewer_id"].strip()
        per_reviewer.append({
            "reviewer_id": reviewer, "rows": len(rows),
            "primary_category_counts": dict(sorted(Counter(r["primary_category"] for r in rows).items())),
            "severity_counts": dict(sorted(Counter(r["severity"] for r in rows).items())),
            "locality_counts": dict(sorted(Counter(r["locality"] for r in rows).items())),
            "pixel_verifiable_counts": dict(sorted(Counter(r["pixel_verifiable"] for r in rows).items())),
            "reference_score_questionable_counts": dict(sorted(Counter(r["reference_score_questionable"] for r in rows).items())),
            "category_by_stratum": cross_counts(rows, "stratum", "primary_category"),
            "category_by_pool": cross_counts(rows, "experiment_pool", "primary_category"),
            "reference_score_questionable_by_stratum": cross_counts(rows, "stratum", "reference_score_questionable"),
            "reference_score_questionable_by_pool": cross_counts(rows, "experiment_pool", "reference_score_questionable"),
        })
    reliability = None
    if len(reviews) == 2:
        left = {r["sample_id"]: r for r in reviews[0]}; right = {r["sample_id"]: r for r in reviews[1]}
        ids = sorted(left)
        reliability = {
            "reviewers": [reviews[0][0]["reviewer_id"], reviews[1][0]["reviewer_id"]],
            "primary_raw_agreement": sum(left[i]["primary_category"] == right[i]["primary_category"] for i in ids)/len(ids),
            "primary_cohen_kappa": cohen_kappa([left[i]["primary_category"] for i in ids], [right[i]["primary_category"] for i in ids], CATEGORIES),
            "severity_raw_agreement": sum(left[i]["severity"] == right[i]["severity"] for i in ids)/len(ids),
            "severity_weighted_kappa": cohen_kappa([left[i]["severity"] for i in ids], [right[i]["severity"] for i in ids], ["not_applicable","minor","material","catastrophic"], "linear"),
        }
    elif len(reviews) > 2:
        raise ValueError("this version supports one or two reviewers")
    return {"schema_version": 1, "analysis_status": "exploratory_post_reveal",
            "contains_row_level_data": False, "reviewer_count": len(reviews),
            "per_reviewer": per_reviewer, "inter_reviewer_reliability": reliability}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--annotations", type=Path, nargs="+", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = summarize(args.reference, args.annotations)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
