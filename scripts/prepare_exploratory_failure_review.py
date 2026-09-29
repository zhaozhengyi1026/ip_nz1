#!/usr/bin/env python3
"""Build the deterministic, Git-ignored exploratory failure-review manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path
from typing import Any

try:
    from .evaluate_audit_selection import number, read_unique
    from .reveal_frozen_test_labels import validate_selection_freeze
except ImportError:
    from evaluate_audit_selection import number, read_unique
    from reveal_frozen_test_labels import validate_selection_freeze


STRATA = (
    "common_error_missed_by_disagreement",
    "disagreement_true_positive",
    "discrepancy_unique_true_positive",
    "discrepancy_false_positive",
)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def stable_rank(seed: int, stratum: str, sample_id: str) -> str:
    return hashlib.sha256(f"{seed}|{stratum}|{sample_id}".encode()).hexdigest()


def prepare(*, feature_path: Path, manifest_path: Path, label_path: Path,
            freeze_path: Path, application_receipt_path: Path, output_path: Path,
            seed: int = 6910, per_stratum: int = 20) -> dict[str, Any]:
    if "hidden_labels" not in output_path.name:
        raise ValueError("row-level review output filename must contain hidden_labels")
    frozen = validate_selection_freeze(
        selection_freeze_path=freeze_path, feature_path=feature_path,
        manifest_path=manifest_path,
        calibration_application_receipt_path=application_receipt_path,
    )
    features, labels = read_unique(feature_path), read_unique(label_path)
    with manifest_path.open(newline="", encoding="utf-8-sig") as handle:
        manifest_rows = list(csv.DictReader(handle))
    manifest = {row["sample_id"]: row for row in manifest_rows}
    if len(manifest) != len(manifest_rows) or set(manifest) != set(features) or set(manifest) != set(labels):
        raise ValueError("manifest, features, and labels must have identical unique sample IDs")

    selections = frozen["pools"]["all"]["budgets"]["b10"]["deterministic"]
    disagreement, discrepancy, combined = map(set, (
        selections["disagreement"], selections["discrepancy"], selections["combined"]
    ))
    candidates: dict[str, list[str]] = {name: [] for name in STRATA}
    computed: dict[str, dict[str, Any]] = {}
    for sample_id, row in features.items():
        y = number(labels[sample_id], "human_score_01")
        s1, s2, audited = (number(row, key) for key in ("judge_1_score", "judge_2_score", "audited_score"))
        error = abs(audited - y)
        significant = error > 0.25
        common = (abs(s1 - s2) <= 0.10 and abs(s1-y) > 0.25 and abs(s2-y) > 0.25
                  and (s1-y) * (s2-y) > 0)
        if common and sample_id not in disagreement:
            stratum = STRATA[0]
        elif significant and sample_id in disagreement:
            stratum = STRATA[1]
        elif significant and sample_id in discrepancy and sample_id not in combined | disagreement:
            stratum = STRATA[2]
        elif not significant and sample_id in discrepancy:
            stratum = STRATA[3]
        else:
            continue
        candidates[stratum].append(sample_id)
        computed[sample_id] = {"human_score_01": y, "absolute_error": error,
                               "significant_error": significant}

    chosen: list[tuple[str, str]] = []
    for stratum in STRATA:
        ranked = sorted(candidates[stratum], key=lambda sid: stable_rank(seed, stratum, sid))
        chosen.extend((stratum, sample_id) for sample_id in ranked[:per_stratum])
    fields = [
        "review_order", "stratum", "sample_id", "experiment_pool", "generator",
        "prompt", "image_path", "judge_1_score", "judge_2_score", "audited_score",
        "human_score_01", "absolute_error", "significant_error", "disagreement",
        "discrepancy", "atomic_failure", "primary_category", "secondary_categories",
        "severity", "locality", "pixel_verifiable", "blind_visual_note",
        "revealed_mechanistic_note", "reviewer_id",
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields); writer.writeheader()
        for index, (stratum, sample_id) in enumerate(chosen, 1):
            row, meta = features[sample_id], manifest[sample_id]
            writer.writerow({
                "review_order": index, "stratum": stratum, "sample_id": sample_id,
                "experiment_pool": meta.get("experiment_pool"), "generator": meta.get("generator"),
                "prompt": meta.get("prompt"),
                "image_path": meta.get("image_path") or meta.get("img_path"),
                "judge_1_score": row.get("judge_1_score"), "judge_2_score": row.get("judge_2_score"),
                "audited_score": row.get("audited_score"), **computed[sample_id],
                "disagreement": row.get("disagreement"), "discrepancy": row.get("discrepancy"),
                "atomic_failure": row.get("atomic_failure"),
            })
    chosen_counts = Counter(stratum for stratum, _ in chosen)
    pool_counts = Counter(manifest[sid].get("experiment_pool", "") for _, sid in chosen)
    return {
        "schema_version": 1, "analysis_status": "exploratory_post_reveal",
        "contains_row_level_labels": True, "output_requires_git_ignore": True,
        "seed": seed, "per_stratum_target": per_stratum,
        "candidate_counts": {name: len(candidates[name]) for name in STRATA},
        "selected_counts": {name: chosen_counts[name] for name in STRATA},
        "selected_pool_counts": dict(sorted(pool_counts.items())),
        "sources": {"features_sha256": sha256(feature_path), "manifest_sha256": sha256(manifest_path),
                    "labels_sha256": sha256(label_path), "freeze_sha256": sha256(freeze_path)},
        "output_sha256": sha256(output_path),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("features", "manifest", "labels", "freeze", "application-receipt", "output", "receipt"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--per-stratum", type=int, default=20)
    args = parser.parse_args()
    result = prepare(feature_path=args.features, manifest_path=args.manifest,
                     label_path=args.labels, freeze_path=args.freeze,
                     application_receipt_path=args.application_receipt,
                     output_path=args.output, seed=args.seed, per_stratum=args.per_stratum)
    args.receipt.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
