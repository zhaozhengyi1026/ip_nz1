#!/usr/bin/env python3
"""Validate a label-free production inference bundle against its manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from collections import Counter
from pathlib import Path, PurePosixPath
from typing import Any


IDENTITY_FIELDS = ("sample_id", "prompt_group", "generator", "img_path")


def _load_json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return value


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _normal_path(value: Any) -> Any:
    return str(PurePosixPath(value.replace("\\", "/"))) if isinstance(value, str) else value


def _finite_probability(value: Any) -> bool:
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and 0.0 <= value <= 1.0
    )


def _manifest_rows(path: Path, expected_rows: int | None) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    required = set(IDENTITY_FIELDS) | {"prompt"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"manifest missing columns: {sorted(required - set(rows[0] if rows else []))}")
    if expected_rows is not None and len(rows) != expected_rows:
        raise ValueError(f"manifest has {len(rows)} rows; expected {expected_rows}")
    sample_ids = [row["sample_id"] for row in rows]
    if any(not value for value in sample_ids) or len(sample_ids) != len(set(sample_ids)):
        raise ValueError("manifest sample_id values must be non-empty and unique")
    prompts: dict[str, str] = {}
    for row in rows:
        group, prompt = row["prompt_group"], row["prompt"]
        if not group:
            raise ValueError("manifest prompt_group values must be non-empty")
        if group in prompts and prompts[group] != prompt:
            raise ValueError(f"manifest prompt_group {group} maps to multiple prompts")
        prompts[group] = prompt
    return rows


def _revision_error(
    artifact: dict[str, Any], expected: str | None, label: str, errors: list[str]
) -> None:
    if expected is not None and artifact.get("revision") != expected:
        errors.append(
            f"{label}: revision {artifact.get('revision')!r} != expected {expected!r}"
        )


def _model_error(
    artifact: dict[str, Any], expected: str | None, label: str, errors: list[str]
) -> None:
    if expected is not None and artifact.get("model_id") != expected:
        errors.append(f"{label}: model_id {artifact.get('model_id')!r} != expected {expected!r}")


def _identity_errors(
    item: dict[str, Any], row: dict[str, str], label: str, errors: list[str]
) -> None:
    for field in IDENTITY_FIELDS:
        actual, expected = item.get(field), row[field]
        if field == "img_path":
            actual, expected = _normal_path(actual), _normal_path(expected)
        if actual != expected:
            errors.append(f"{label}: {field} {actual!r} != manifest {expected!r}")


def _validate_repeat_and_batch(
    artifact: dict[str, Any], rows_by_id: dict[str, dict[str, str]], label: str, errors: list[str]
) -> None:
    repeat = artifact.get("determinism_repeat")
    if not isinstance(repeat, dict):
        errors.append(f"{label}: determinism_repeat must be an object")
    else:
        if repeat.get("sample_id") not in rows_by_id:
            errors.append(f"{label}: repeat sample_id is not in manifest")
        for key in ("first_score", "repeat_score"):
            if not _finite_probability(repeat.get(key)):
                errors.append(f"{label}: repeat {key} is not a finite probability")
        difference = repeat.get("absolute_difference")
        if not _finite_probability(difference):
            errors.append(f"{label}: repeat absolute_difference is invalid")
        elif all(_finite_probability(repeat.get(k)) for k in ("first_score", "repeat_score")):
            expected = abs(repeat["first_score"] - repeat["repeat_score"])
            if not math.isclose(difference, expected, abs_tol=1e-8):
                errors.append(f"{label}: repeat absolute_difference is inconsistent")
        if not isinstance(repeat.get("same_generated_token_ids"), bool):
            errors.append(f"{label}: repeat same_generated_token_ids must be boolean")

    batch = artifact.get("batch_consistency")
    if not isinstance(batch, dict) or not isinstance(batch.get("scores"), list):
        errors.append(f"{label}: batch_consistency with scores list is required")
        return
    scores = batch["scores"]
    if batch.get("batch_size") != len(scores) or len(scores) < 2:
        errors.append(f"{label}: batch_size must equal scores length and be at least 2")
    ids = [item.get("sample_id") for item in scores if isinstance(item, dict)]
    if len(ids) != len(scores) or len(ids) != len(set(ids)) or any(i not in rows_by_id for i in ids):
        errors.append(f"{label}: batch sample IDs must be unique manifest IDs")
    differences: list[float] = []
    for index, item in enumerate(scores):
        if not isinstance(item, dict):
            errors.append(f"{label}: batch score {index} is not an object")
            continue
        for key in ("normalized_yes_probability", "single_score"):
            if not _finite_probability(item.get(key)):
                errors.append(f"{label}: batch score {index} {key} is invalid")
        difference = item.get("absolute_difference")
        if not _finite_probability(difference):
            errors.append(f"{label}: batch score {index} absolute_difference is invalid")
        else:
            differences.append(difference)
            if all(_finite_probability(item.get(k)) for k in ("normalized_yes_probability", "single_score")):
                expected = abs(item["normalized_yes_probability"] - item["single_score"])
                if not math.isclose(difference, expected, abs_tol=1e-8):
                    errors.append(f"{label}: batch score {index} difference is inconsistent")
    maximum = batch.get("maximum_absolute_difference")
    if not _finite_probability(maximum) or (differences and not math.isclose(maximum, max(differences), abs_tol=1e-8)):
        errors.append(f"{label}: maximum_absolute_difference is invalid or inconsistent")


def _validate_holistic(
    artifact: dict[str, Any], rows: list[dict[str, str]], label: str,
    expected_model: str | None, expected_revision: str | None,
    manifest_sha256: str, errors: list[str],
) -> dict[str, Any]:
    _model_error(artifact, expected_model, label, errors)
    _revision_error(artifact, expected_revision, label, errors)
    if artifact.get("manifest_sha256") != manifest_sha256:
        errors.append(f"{label}: manifest_sha256 does not match supplied manifest")
    rows_by_id = {row["sample_id"]: row for row in rows}
    results, failures = artifact.get("results"), artifact.get("failures")
    if not isinstance(results, list) or not isinstance(failures, list):
        errors.append(f"{label}: results and failures must be lists")
        return {"results": 0, "failures": 0, "covered_samples": 0}
    result_ids: list[Any] = []
    failure_ids: list[Any] = []
    for index, item in enumerate(results):
        if not isinstance(item, dict):
            errors.append(f"{label}: result {index} is not an object")
            continue
        sample_id = item.get("sample_id")
        result_ids.append(sample_id)
        if sample_id not in rows_by_id:
            errors.append(f"{label}: result {index} has unknown sample_id {sample_id!r}")
        else:
            _identity_errors(item, rows_by_id[sample_id], f"{label} result {sample_id}", errors)
        for key in ("normalized_yes_probability", "yes_no_total_probability_mass"):
            if not _finite_probability(item.get(key)):
                errors.append(f"{label}: result {sample_id} {key} is not a finite probability")
    for index, item in enumerate(failures):
        if not isinstance(item, dict):
            errors.append(f"{label}: failure {index} is not an object")
            continue
        sample_id = item.get("sample_id")
        failure_ids.append(sample_id)
        if sample_id not in rows_by_id:
            errors.append(f"{label}: failure {index} has unknown sample_id {sample_id!r}")
    duplicates = [key for key, count in Counter(result_ids).items() if count > 1]
    if duplicates:
        errors.append(f"{label}: duplicate result sample IDs: {duplicates}")
    covered = set(result_ids) | set(failure_ids)
    missing = sorted(set(rows_by_id) - covered)
    if missing:
        errors.append(f"{label}: uncovered manifest sample IDs: {missing}")
    _validate_repeat_and_batch(artifact, rows_by_id, label, errors)
    return {"results": len(results), "failures": len(failures), "covered_samples": len(covered)}


def _question_groups(
    artifact: dict[str, Any], rows_by_group: dict[str, dict[str, str]], errors: list[str]
) -> tuple[dict[str, dict[str, Any]], set[str]]:
    records, failures = artifact.get("records"), artifact.get("failures")
    if not isinstance(records, list) or not isinstance(failures, list):
        errors.append("questions: records and failures must be lists")
        return {}, set()
    record_map: dict[str, dict[str, Any]] = {}
    failure_groups: set[str] = set()
    for kind, items in (("record", records), ("failure", failures)):
        for index, item in enumerate(items):
            if not isinstance(item, dict):
                errors.append(f"questions: {kind} {index} is not an object")
                continue
            group = item.get("prompt_group")
            if group not in rows_by_group:
                errors.append(f"questions: {kind} {index} has unknown prompt_group {group!r}")
                continue
            if item.get("prompt") != rows_by_group[group]["prompt"]:
                errors.append(f"questions: {kind} {group} prompt differs from manifest")
            if group in record_map or group in failure_groups:
                errors.append(f"questions: duplicate prompt_group {group}")
            elif kind == "record":
                record_map[group] = item
            else:
                failure_groups.add(group)
    covered = set(record_map) | failure_groups
    missing = sorted(set(rows_by_group) - covered)
    if missing:
        errors.append(f"questions: uncovered prompt groups: {missing}")
    return record_map, failure_groups


def _validate_atomic(
    artifact: dict[str, Any], rows: list[dict[str, str]], question_records: dict[str, dict[str, Any]],
    question_failures: set[str], expected_revision: str | None, question_path: Path,
    expected_model: str | None, expected_question_sha256: str | None,
    manifest_sha256: str, errors: list[str],
) -> dict[str, Any]:
    _model_error(artifact, expected_model, "atomic", errors)
    _revision_error(artifact, expected_revision, "atomic", errors)
    rows_by_id = {row["sample_id"]: row for row in rows}
    results, failures = artifact.get("results"), artifact.get("failures")
    if not isinstance(results, list) or not isinstance(failures, list):
        errors.append("atomic: results and failures must be lists")
        return {"results": 0, "failures": 0}
    artifact_question_path = artifact.get("question_artifact")
    if not isinstance(artifact_question_path, str) or Path(artifact_question_path).name != question_path.name:
        errors.append("atomic: question_artifact basename does not match supplied question artifact")
    actual_sha = _sha256(question_path)
    lineage_sha = artifact.get("question_artifact_sha256")
    if lineage_sha != actual_sha:
        errors.append("atomic: question_artifact_sha256 does not match supplied file")
    if artifact.get("manifest_sha256") != manifest_sha256:
        errors.append("atomic: manifest_sha256 does not match supplied manifest")
    if expected_question_sha256 is not None and actual_sha != expected_question_sha256:
        errors.append("questions: SHA-256 does not match expected value")

    result_ids: list[Any] = []
    result_groups: set[str] = set()
    for index, item in enumerate(results):
        if not isinstance(item, dict):
            errors.append(f"atomic: result {index} is not an object")
            continue
        sample_id, group = item.get("sample_id"), item.get("prompt_group")
        result_ids.append(sample_id)
        if sample_id not in rows_by_id:
            errors.append(f"atomic: result {index} has unknown sample_id {sample_id!r}")
            continue
        _identity_errors(item, rows_by_id[sample_id], f"atomic result {sample_id}", errors)
        result_groups.add(group)
        questions = item.get("questions")
        count = item.get("atomic_question_count")
        failure_count = item.get("atomic_failure_count")
        if not isinstance(questions, list) or not isinstance(count, int) or count != len(questions):
            errors.append(f"atomic: result {sample_id} question count/list is inconsistent")
            continue
        if group in question_failures:
            if count != 0 or questions or item.get("atomic_mean_raw") is not None or item.get("atomic_min_raw") is not None:
                errors.append(f"atomic: question-generation failure {group} must have zero questions and null scores")
            if not isinstance(failure_count, int) or failure_count < 1:
                errors.append(f"atomic: question-generation failure {group} needs failure_count >= 1")
        elif group in question_records:
            expected_questions = question_records[group].get("questions")
            if not isinstance(expected_questions, list):
                errors.append(f"questions: record {group} questions must be a list")
                continue
            invalid_count = item.get("atomic_invalid_count", 0)
            if not isinstance(invalid_count, int) or invalid_count < 0:
                errors.append(f"atomic: result {group} atomic_invalid_count is invalid")
                invalid_count = 0
            if count + invalid_count != len(expected_questions):
                errors.append(f"atomic: result {group} does not account for all frozen questions")
            if count <= 0:
                if expected_questions:
                    errors.append(f"atomic: successful question group {group} has no scored questions")
                elif (
                    failure_count != 1
                    or item.get("atomic_unavailability_reason") != "no_valid_frozen_questions"
                    or item.get("atomic_mean_raw") is not None
                    or item.get("atomic_min_raw") is not None
                ):
                    errors.append(
                        f"atomic: zero-question group {group} must be explicit atomic unavailability"
                    )
            frozen_by_id = {
                question.get("id"): question
                for question in expected_questions
                if isinstance(question, dict) and isinstance(question.get("id"), str)
            }
            seen_question_ids: set[str] = set()
            expected_scores: list[float] = []
            for q_index, question in enumerate(questions):
                if not isinstance(question, dict):
                    errors.append(f"atomic: result {group} question {q_index} is not an object")
                    continue
                question_id = question.get("id")
                if question_id not in frozen_by_id or question_id in seen_question_ids:
                    errors.append(f"atomic: result {group} question {q_index} has unknown/duplicate id")
                else:
                    seen_question_ids.add(question_id)
                    frozen = frozen_by_id[question_id]
                    for key in ("question", "answer", "type"):
                        if key in frozen and question.get(key) != frozen[key]:
                            errors.append(
                                f"atomic: result {group} question {question_id} {key} differs from frozen artifact"
                            )
                for key in ("normalized_yes_probability", "normalized_no_probability", "yes_no_total_probability_mass", "expected_answer_probability"):
                    if not _finite_probability(question.get(key)):
                        errors.append(f"atomic: result {group} question {q_index} {key} is invalid")
                yes, no = question.get("normalized_yes_probability"), question.get("normalized_no_probability")
                if _finite_probability(yes) and _finite_probability(no) and not math.isclose(yes + no, 1.0, abs_tol=1e-5):
                    errors.append(f"atomic: result {group} question {q_index} Yes/No probabilities do not sum to 1")
                expected_probability = question.get("expected_answer_probability")
                answer = question.get("answer")
                target = yes if answer == "Yes" else no if answer == "No" else None
                if _finite_probability(expected_probability):
                    expected_scores.append(expected_probability)
                    if not _finite_probability(target) or not math.isclose(expected_probability, target, abs_tol=1e-6):
                        errors.append(f"atomic: result {group} question {q_index} expected-answer score is inconsistent")
            for key in ("atomic_mean_raw", "atomic_min_raw"):
                if count and not _finite_probability(item.get(key)):
                    errors.append(f"atomic: result {group} {key} is not a finite probability")
                if not count and item.get(key) is not None:
                    errors.append(f"atomic: result {group} {key} must be null with zero questions")
            if len(expected_scores) == count and count:
                if not math.isclose(item.get("atomic_mean_raw", math.nan), sum(expected_scores) / count, abs_tol=1e-8):
                    errors.append(f"atomic: result {group} atomic_mean_raw is inconsistent")
                if not math.isclose(item.get("atomic_min_raw", math.nan), min(expected_scores), abs_tol=1e-8):
                    errors.append(f"atomic: result {group} atomic_min_raw is inconsistent")
    if len(result_ids) != len(set(result_ids)):
        errors.append("atomic: duplicate result sample IDs")
    missing = sorted(set(rows_by_id) - set(result_ids))
    extra_failure_ids = []
    for index, failure in enumerate(failures):
        if not isinstance(failure, dict) or failure.get("sample_id") not in rows_by_id:
            extra_failure_ids.append(index)
    if missing:
        errors.append(f"atomic: results must contain all manifest samples; missing {missing}")
    if extra_failure_ids:
        errors.append(f"atomic: failures with unknown/missing sample_id at indexes {extra_failure_ids}")
    if result_groups != set(question_records) | question_failures:
        errors.append("atomic: result groups do not equal frozen question record/failure groups")
    return {"results": len(results), "failures": len(failures), "question_artifact_sha256": actual_sha}


def validate_bundle(
    manifest_path: Path, qwen_path: Path, gemma_path: Path, atomic_path: Path,
    questions_path: Path, *, expected_rows: int | None = 400,
    expected_qwen_revision: str | None = None, expected_gemma_revision: str | None = None,
    expected_atomic_revision: str | None = None, expected_question_revision: str | None = None,
    expected_qwen_model: str | None = None, expected_gemma_model: str | None = None,
    expected_atomic_model: str | None = None,
    expected_question_sha256: str | None = None,
    expected_question_records: int | None = 365,
    expected_question_failures: int | None = 35,
) -> dict[str, Any]:
    errors: list[str] = []
    rows = _manifest_rows(manifest_path, expected_rows)
    manifest_sha256 = _sha256(manifest_path)
    rows_by_group = {row["prompt_group"]: row for row in rows}
    questions = _load_json(questions_path)
    _revision_error(questions, expected_question_revision, "questions", errors)
    question_records, question_failures = _question_groups(questions, rows_by_group, errors)
    if expected_question_records is not None and len(question_records) != expected_question_records:
        errors.append(
            f"questions: {len(question_records)} records != expected {expected_question_records}"
        )
    if expected_question_failures is not None and len(question_failures) != expected_question_failures:
        errors.append(
            f"questions: {len(question_failures)} failures != expected {expected_question_failures}"
        )
    qwen = _validate_holistic(
        _load_json(qwen_path), rows, "qwen_holistic", expected_qwen_model,
        expected_qwen_revision,
        manifest_sha256, errors,
    )
    gemma = _validate_holistic(
        _load_json(gemma_path), rows, "gemma_holistic", expected_gemma_model,
        expected_gemma_revision,
        manifest_sha256, errors,
    )
    atomic = _validate_atomic(
        _load_json(atomic_path), rows, question_records, question_failures,
        expected_atomic_revision, questions_path, expected_atomic_model,
        expected_question_sha256,
        manifest_sha256, errors,
    )
    return {
        "schema_version": 1,
        "validation_type": "label_free_inference_bundle",
        "valid": not errors,
        "manifest_rows": len(rows),
        "question_records": len(question_records),
        "question_generation_failures": len(question_failures),
        "artifacts": {"qwen_holistic": qwen, "gemma_holistic": gemma, "atomic": atomic},
        "input_sha256": {
            "manifest": manifest_sha256,
            "questions": _sha256(questions_path),
            "qwen_holistic": _sha256(qwen_path),
            "gemma_holistic": _sha256(gemma_path),
            "atomic": _sha256(atomic_path),
        },
        "error_count": len(errors),
        "errors": errors,
        "human_labels_read": False,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--qwen-holistic", type=Path, required=True)
    parser.add_argument("--gemma-holistic", type=Path, required=True)
    parser.add_argument("--atomic", type=Path, required=True)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, default=400)
    parser.add_argument("--expected-qwen-revision")
    parser.add_argument("--expected-gemma-revision")
    parser.add_argument("--expected-atomic-revision")
    parser.add_argument("--expected-question-revision")
    parser.add_argument("--expected-qwen-model")
    parser.add_argument("--expected-gemma-model")
    parser.add_argument("--expected-atomic-model")
    parser.add_argument("--expected-question-sha256")
    parser.add_argument("--expected-question-records", type=int, default=365)
    parser.add_argument("--expected-question-failures", type=int, default=35)
    args = parser.parse_args()
    try:
        report = validate_bundle(
            args.manifest, args.qwen_holistic, args.gemma_holistic, args.atomic, args.questions,
            expected_rows=args.expected_rows,
            expected_qwen_revision=args.expected_qwen_revision,
            expected_gemma_revision=args.expected_gemma_revision,
            expected_atomic_revision=args.expected_atomic_revision,
            expected_question_revision=args.expected_question_revision,
            expected_qwen_model=args.expected_qwen_model,
            expected_gemma_model=args.expected_gemma_model,
            expected_atomic_model=args.expected_atomic_model,
            expected_question_sha256=args.expected_question_sha256,
            expected_question_records=args.expected_question_records,
            expected_question_failures=args.expected_question_failures,
        )
    except Exception as error:
        report = {
            "schema_version": 1, "validation_type": "label_free_inference_bundle",
            "valid": False, "error_count": 1, "errors": [f"{type(error).__name__}: {error}"],
            "human_labels_read": False,
        }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if not report["valid"]:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
