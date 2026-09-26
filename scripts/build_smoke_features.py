#!/usr/bin/env python3
"""Join holistic and atomic smoke artifacts into an uncalibrated diagnostic CSV."""

from __future__ import annotations

import argparse
import csv
import json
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


def main() -> None:
    args = parse_args()
    judge_1_artifact, judge_1 = load_results(args.judge_1)
    judge_2_artifact, judge_2 = load_results(args.judge_2)
    atomic_artifact, atomic = load_results(args.atomic)
    if set(judge_1) != set(judge_2) or set(judge_1) != set(atomic):
        raise ValueError("sample_id sets differ across smoke artifacts")

    rows: list[dict[str, Any]] = []
    for sample_id, atomic_row in atomic.items():
        score_1 = float(judge_1[sample_id]["normalized_yes_probability"])
        score_2 = float(judge_2[sample_id]["normalized_yes_probability"])
        atomic_score = float(atomic_row["atomic_mean_raw"])
        holistic_mean = (score_1 + score_2) / 2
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
                "discrepancy_raw_uncalibrated": abs(holistic_mean - atomic_score),
                "atomic_min_raw": atomic_row["atomic_min_raw"],
                "atomic_question_count": atomic_row["atomic_question_count"],
                "atomic_invalid_count": atomic_row["atomic_invalid_count"],
                "atomic_failure_count": atomic_row["atomic_failure_count"],
                "atomic_question_coverage_pass": str(atomic_row["coverage_pass"]).lower(),
            }
        )

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    print(f"wrote {args.output}: {len(rows)} rows")


if __name__ == "__main__":
    main()
