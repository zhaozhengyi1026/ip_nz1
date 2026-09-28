#!/usr/bin/env python3
"""Summarize label-free measured costs for holistic and atomic audit signals."""

from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
from typing import Any


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"artifact root must be an object: {path}")
    return value


def finite_nonnegative(value: Any, label: str) -> float:
    try:
        result = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"invalid {label}") from error
    if result < 0 or result != result or result == float("inf"):
        raise ValueError(f"invalid {label}")
    return result


def holistic_cost(artifact: dict[str, Any]) -> dict[str, Any]:
    results = artifact.get("results")
    failures = artifact.get("failures")
    if not isinstance(results, list) or not isinstance(failures, list):
        raise ValueError("holistic artifact must contain results and failures lists")
    ids = [row.get("sample_id") for row in results]
    if any(not isinstance(sample_id, str) or not sample_id for sample_id in ids):
        raise ValueError("holistic result has an invalid sample_id")
    if len(ids) != len(set(ids)):
        raise ValueError("holistic results contain duplicate sample IDs")
    inference_seconds = sum(
        finite_nonnegative(row.get("inference_seconds"), "holistic inference_seconds")
        for row in results
    )
    attempts = sum(int(row.get("attempts", 1)) for row in results)
    if attempts < len(results):
        raise ValueError("holistic attempts cannot be smaller than result count")
    resolved_ids = set(ids)
    unresolved_failure_attempts = sum(
        failure.get("sample_id") not in resolved_ids for failure in failures
    )
    return {
        "model_id": artifact.get("model_id"),
        "revision": artifact.get("revision"),
        "result_rows": len(results),
        "failure_records": len(failures),
        "completed_visual_calls": len(results),
        "attempted_visual_calls": attempts + unresolved_failure_attempts,
        "input_tokens": sum(int(row["input_token_count"]) for row in results),
        "generated_tokens": sum(len(row.get("generated_token_ids", [])) for row in results),
        "measured_inference_seconds": inference_seconds,
        "mean_inference_seconds_per_result": inference_seconds / len(results) if results else None,
        "load_seconds": finite_nonnegative(artifact.get("load_seconds", 0), "load_seconds"),
        "load_peak_memory_bytes": artifact.get("load_peak_memory_bytes"),
        "inference_peak_memory_bytes": artifact.get("inference_peak_memory_bytes"),
    }


def atomic_scoring_cost(artifact: dict[str, Any]) -> dict[str, Any]:
    results = artifact.get("results")
    failures = artifact.get("failures")
    if not isinstance(results, list) or not isinstance(failures, list):
        raise ValueError("atomic artifact must contain results and failures lists")
    ids = [row.get("sample_id") for row in results]
    if len(ids) != len(set(ids)) or any(not isinstance(value, str) or not value for value in ids):
        raise ValueError("atomic results must have unique non-empty sample IDs")
    questions = []
    for row in results:
        row_questions = row.get("questions")
        if not isinstance(row_questions, list):
            raise ValueError("atomic result questions must be a list")
        if int(row.get("atomic_question_count", -1)) != len(row_questions):
            raise ValueError("atomic question count mismatch")
        questions.extend(row_questions)
    seconds = sum(
        finite_nonnegative(row.get("inference_seconds"), "atomic inference_seconds")
        for row in questions
    )
    return {
        "model_id": artifact.get("model_id"),
        "revision": artifact.get("revision"),
        "result_rows": len(results),
        "runtime_failure_records": len(failures),
        "atomic_unavailable_rows": sum(int(row.get("atomic_failure_count", 0)) > 0 for row in results),
        "completed_visual_calls": len(questions),
        "input_tokens": sum(int(row["input_token_count"]) for row in questions),
        "nonempty_generated_answers": sum(
            bool(str(row.get("generated_text", ""))) for row in questions
        ),
        "measured_inference_seconds": seconds,
        "mean_inference_seconds_per_question": seconds / len(questions) if questions else None,
        "mean_questions_per_sample": len(questions) / len(results) if results else None,
        "load_seconds": finite_nonnegative(artifact.get("load_seconds", 0), "load_seconds"),
        "inference_peak_memory_bytes": artifact.get("inference_peak_memory_bytes"),
    }


def generation_records(artifact: dict[str, Any]) -> list[dict[str, Any]]:
    records = artifact.get("records")
    failures = artifact.get("failures")
    if not isinstance(records, list) or not isinstance(failures, list):
        raise ValueError("question artifact must contain records and failures lists")
    groups = [row.get("prompt_group") for row in records + failures]
    if len(groups) != len(set(groups)) or any(not isinstance(group, str) or not group for group in groups):
        raise ValueError("question artifact groups must be unique and non-empty")
    calls: list[dict[str, Any]] = []
    for record in records:
        for key in ("claim_generation", "question_generation"):
            value = record.get(key)
            if isinstance(value, dict):
                calls.append(value)
        repairs = record.get("claim_repair_generations", [])
        if not isinstance(repairs, list):
            raise ValueError("claim_repair_generations must be a list")
        calls.extend(repair for repair in repairs if isinstance(repair, dict))
    return calls


def question_generation_cost(artifact: dict[str, Any]) -> dict[str, Any]:
    calls = generation_records(artifact)
    seconds = sum(
        finite_nonnegative(call.get("inference_seconds"), "generation inference_seconds")
        for call in calls
    )
    return {
        "model_id": artifact.get("model_id"),
        "revision": artifact.get("revision"),
        "prompt_groups": len(artifact["records"]) + len(artifact["failures"]),
        "successful_prompt_groups": len(artifact["records"]),
        "failed_prompt_groups": len(artifact["failures"]),
        "measured_successful_generation_calls": len(calls),
        "input_tokens_successful_records": sum(int(call["input_token_count"]) for call in calls),
        "generated_tokens_successful_records": sum(int(call["generated_token_count"]) for call in calls),
        "measured_inference_seconds_successful_records": seconds,
        "timing_is_lower_bound": bool(artifact["failures"]),
        "timing_lower_bound_reason": (
            "failed prompt-group records do not preserve per-call timing"
            if artifact["failures"] else None
        ),
        "load_seconds": finite_nonnegative(artifact.get("load_seconds", 0), "load_seconds"),
        "inference_peak_memory_bytes": artifact.get("inference_peak_memory_bytes"),
    }


def summarize(
    *, qwen_holistic_path: Path, gemma_holistic_path: Path,
    atomic_path: Path, questions_path: Path,
) -> dict[str, Any]:
    qwen = holistic_cost(load(qwen_holistic_path))
    gemma = holistic_cost(load(gemma_holistic_path))
    atomic = atomic_scoring_cost(load(atomic_path))
    questions = question_generation_cost(load(questions_path))
    row_counts = {qwen["result_rows"], gemma["result_rows"], atomic["result_rows"]}
    if len(row_counts) != 1:
        raise ValueError("holistic and atomic artifacts have different result-row counts")
    baseline_seconds = qwen["measured_inference_seconds"] + gemma["measured_inference_seconds"]
    baseline_calls = qwen["completed_visual_calls"] + gemma["completed_visual_calls"]
    incremental_seconds = atomic["measured_inference_seconds"]
    incremental_calls = atomic["completed_visual_calls"]
    return {
        "schema_version": 1,
        "summary_type": "label_free_measured_inference_costs",
        "human_labels_read": False,
        "sample_rows": qwen["result_rows"],
        "inputs_sha256": {
            "qwen_holistic": sha256(qwen_holistic_path),
            "gemma_holistic": sha256(gemma_holistic_path),
            "atomic_scoring": sha256(atomic_path),
            "question_generation": sha256(questions_path),
        },
        "qwen_holistic": qwen,
        "gemma_holistic": gemma,
        "atomic_scoring": atomic,
        "question_generation": questions,
        "selection_signal_cost_layers": {
            "two_holistic_baseline": {
                "completed_visual_calls": baseline_calls,
                "measured_inference_seconds": baseline_seconds,
            },
            "atomic_increment_excluding_prompt_only_generation": {
                "completed_visual_calls": incremental_calls,
                "measured_inference_seconds": incremental_seconds,
                "visual_call_ratio_to_two_holistic_baseline": (
                    incremental_calls / baseline_calls if baseline_calls else None
                ),
                "inference_time_ratio_to_two_holistic_baseline": (
                    incremental_seconds / baseline_seconds if baseline_seconds else None
                ),
            },
        },
        "implementation_sha256": sha256(Path(__file__).resolve()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--qwen-holistic", type=Path, required=True)
    parser.add_argument("--gemma-holistic", type=Path, required=True)
    parser.add_argument("--atomic", type=Path, required=True)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = summarize(
        qwen_holistic_path=args.qwen_holistic,
        gemma_holistic_path=args.gemma_holistic,
        atomic_path=args.atomic,
        questions_path=args.questions,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"wrote label-free cost summary to {args.output}")


if __name__ == "__main__":
    main()
