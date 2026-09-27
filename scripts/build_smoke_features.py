#!/usr/bin/env python3
"""Join holistic and atomic smoke artifacts into an uncalibrated diagnostic CSV."""

from __future__ import annotations

import argparse
import csv
import json
import math
from pathlib import Path
from typing import Any


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--judge-1", type=Path, required=True)
    parser.add_argument("--judge-2", type=Path, required=True)
    parser.add_argument("--atomic", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def load_results(path: Path) -> tuple[dict[str, Any], dict[str, dict[str, Any]]]:
    artifact = json.loads(path.read_text(encoding="utf-8"))
    rows = {row["sample_id"]: row for row in artifact["results"]}
    if len(rows) != len(artifact["results"]):
        raise ValueError(f"duplicate sample_id in {path}")
    return artifact, rows


def _probability(value: Any, *, field: str, sample_id: str) -> float:
    score = float(value)
    if not math.isfinite(score) or not 0.0 <= score <= 1.0:
        raise ValueError(f"{field} for {sample_id} is not a finite probability: {value!r}")
    return score


def build_feature_rows(
    judge_1_artifact: dict[str, Any],
    judge_1: dict[str, dict[str, Any]],
    judge_2_artifact: dict[str, Any],
    judge_2: dict[str, dict[str, Any]],
    atomic: dict[str, dict[str, Any]],
) -> list[dict[str, Any]]:
    if not judge_1:
        raise ValueError("smoke artifacts contain no samples")
    if set(judge_1) != set(judge_2) or set(judge_1) != set(atomic):
        raise ValueError("sample_id sets differ across smoke artifacts")

    rows: list[dict[str, Any]] = []
    identity_fields = ("prompt_group", "generator", "img_path")
    for sample_id in sorted(atomic):
        atomic_row = atomic[sample_id]
        for field in identity_fields:
            values = (judge_1[sample_id][field], judge_2[sample_id][field], atomic_row[field])
            if len(set(values)) != 1:
                raise ValueError(f"{field} differs across artifacts for {sample_id}: {values!r}")

        score_1 = _probability(
            judge_1[sample_id]["normalized_yes_probability"],
            field="judge_1_score_raw",
            sample_id=sample_id,
        )
        score_2 = _probability(
            judge_2[sample_id]["normalized_yes_probability"],
            field="judge_2_score_raw",
            sample_id=sample_id,
        )
        holistic_mean = (score_1 + score_2) / 2
        atomic_failure = atomic_row.get("atomic_mean_raw") is None
        atomic_score: float | str
        atomic_min: float | str
        discrepancy: float | str
        if atomic_failure:
            atomic_score = ""
            atomic_min = ""
            discrepancy = ""
        else:
            atomic_score = _probability(
                atomic_row["atomic_mean_raw"], field="atomic_mean_raw", sample_id=sample_id
            )
            atomic_min = _probability(
                atomic_row["atomic_min_raw"], field="atomic_min_raw", sample_id=sample_id
            )
            discrepancy = abs(holistic_mean - atomic_score)
        rows.append(
            {
                "sample_id": sample_id,
                "prompt_group": atomic_row["prompt_group"],
                "generator": atomic_row["generator"],
                "img_path": atomic_row["img_path"],
                "judge_1_model": judge_1_artifact["model_id"],
                "judge_1_score_raw": score_1,
                "judge_2_model": judge_2_artifact["model_id"],
                "judge_2_score_raw": score_2,
                "holistic_mean_raw_uncalibrated": holistic_mean,
                "disagreement_raw_uncalibrated": abs(score_1 - score_2),
                "atomic_mean_raw": atomic_score,
                "discrepancy_raw_uncalibrated": discrepancy,
                "atomic_min_raw": atomic_min,
                "atomic_question_count": atomic_row["atomic_question_count"],
                "atomic_invalid_count": atomic_row["atomic_invalid_count"],
                "atomic_failure_count": atomic_row["atomic_failure_count"],
                "atomic_failure": str(atomic_failure).lower(),
                "atomic_question_coverage_pass": str(atomic_row["coverage_pass"]).lower(),
            }
        )
    return rows


def main() -> None:
    args = parse_args()
    judge_1_artifact, judge_1 = load_results(args.judge_1)
    judge_2_artifact, judge_2 = load_results(args.judge_2)
    _, atomic = load_results(args.atomic)
    rows = build_feature_rows(judge_1_artifact, judge_1, judge_2_artifact, judge_2, atomic)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {args.output}: {len(rows)} rows")


if __name__ == "__main__":
    main()
