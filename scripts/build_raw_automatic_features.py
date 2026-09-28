#!/usr/bin/env python3
"""Build and freeze a label-free raw automatic-feature table.

This is deliberately upstream of development-label calibration.  It consumes
only the image manifest and the two holistic plus one atomic inference
artifacts; no human-label input is accepted.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import subprocess
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any


FORBIDDEN_LABEL_FIELDS = {
    "human_score_raw_1_5", "human_score_01", "human_total_score",
    "human_rater_count", "is_error", "error", "label",
}
IDENTITY_FIELDS = ("sample_id", "prompt_group", "generator", "img_path")
FIELDNAMES = (
    "sample_id", "prompt_group", "generator", "img_path",
    "judge_1_model", "judge_1_revision", "judge_1_score_raw",
    "judge_2_model", "judge_2_revision", "judge_2_score_raw",
    "holistic_mean_raw_uncalibrated", "disagreement_raw_uncalibrated",
    "holistic_failure_judge_1", "holistic_failure_judge_2",
    "atomic_model", "atomic_revision", "atomic_mean_raw", "atomic_min_raw",
    "atomic_question_count", "atomic_invalid_count", "atomic_failure_count",
    "atomic_failure", "atomic_question_coverage_pass",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _json(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"{path}: JSON root must be an object")
    return value


def _forbidden_label_fields(fields: set[str]) -> list[str]:
    """Fail closed on known labels and obvious label-bearing column names."""
    forbidden: list[str] = []
    for field in fields:
        normalized = field.strip().lower()
        if (
            normalized in FORBIDDEN_LABEL_FIELDS
            or "label" in normalized
            or normalized.startswith("human_")
            or normalized.startswith("rater_")
            or normalized.endswith("_error")
            or normalized.endswith("_target")
        ):
            forbidden.append(field)
    return sorted(forbidden)


def _normal_path(value: Any) -> str:
    if not isinstance(value, str):
        raise ValueError(f"image path must be a string, got {value!r}")
    return str(PurePosixPath(value.replace("\\", "/")))


def _probability(value: Any, field: str, sample_id: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{field} for {sample_id} is not a probability")
    try:
        score = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{field} for {sample_id} is not a probability") from error
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError(f"{field} for {sample_id} is not a finite probability")
    return score


def load_manifest(path: Path, expected_rows: int | None) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        fields = set(reader.fieldnames or [])
        forbidden = _forbidden_label_fields(fields)
        missing = sorted(set(IDENTITY_FIELDS) - fields)
        if forbidden:
            raise ValueError(f"manifest contains forbidden label fields: {forbidden}")
        if missing:
            raise ValueError(f"manifest missing identity fields: {missing}")
        rows = list(reader)
    if expected_rows is not None and len(rows) != expected_rows:
        raise ValueError(f"manifest has {len(rows)} rows; expected {expected_rows}")
    ids = [row["sample_id"] for row in rows]
    if not rows or any(not item for item in ids) or len(ids) != len(set(ids)):
        raise ValueError("manifest sample_id values must be non-empty and unique")
    return rows


def _result_map(artifact: dict[str, Any], label: str) -> dict[str, dict[str, Any]]:
    results = artifact.get("results")
    if not isinstance(results, list):
        raise ValueError(f"{label}: results must be a list")
    if artifact.get("failures") not in ([], None):
        raise ValueError(f"{label}: inference failures are not supported by the frozen raw schema")
    mapped: dict[str, dict[str, Any]] = {}
    for index, row in enumerate(results):
        if not isinstance(row, dict) or not isinstance(row.get("sample_id"), str):
            raise ValueError(f"{label}: invalid result at index {index}")
        if row["sample_id"] in mapped:
            raise ValueError(f"{label}: duplicate sample_id {row['sample_id']}")
        mapped[row["sample_id"]] = row
    return mapped


def _lineage(artifact: dict[str, Any], manifest_sha: str, label: str) -> None:
    if artifact.get("manifest_sha256") != manifest_sha:
        raise ValueError(f"{label}: manifest_sha256 does not match supplied manifest")
    for field in ("model_id", "revision"):
        if not isinstance(artifact.get(field), str) or not artifact[field]:
            raise ValueError(f"{label}: non-empty {field} is required")


def _validate_bundle_receipt(
    report: dict[str, Any], *, manifest_path: Path, questions_path: Path,
    judge_1_path: Path, judge_2_path: Path, atomic_path: Path,
) -> None:
    if report.get("schema_version") != 1:
        raise ValueError("bundle validation report schema_version must be 1")
    if report.get("validation_type") != "label_free_inference_bundle":
        raise ValueError("invalid bundle validation report type")
    if report.get("valid") is not True or report.get("human_labels_read") is not False:
        raise ValueError("bundle validation report must be valid and label-free")
    if report.get("error_count") != 0 or report.get("errors") != []:
        raise ValueError("bundle validation report contains errors")
    hashes = report.get("input_sha256")
    if not isinstance(hashes, dict):
        raise ValueError("bundle validation report input_sha256 must be an object")
    expected = {
        "manifest": sha256(manifest_path),
        "questions": sha256(questions_path),
        "qwen_holistic": sha256(judge_1_path),
        "gemma_holistic": sha256(judge_2_path),
        "atomic": sha256(atomic_path),
    }
    mismatches = [name for name, digest in expected.items() if hashes.get(name) != digest]
    if mismatches:
        raise ValueError(
            "bundle validation report does not match supplied inputs: " + ", ".join(mismatches)
        )


def build_rows(
    manifest: list[dict[str, str]], judge_1_artifact: dict[str, Any],
    judge_2_artifact: dict[str, Any], atomic_artifact: dict[str, Any],
) -> list[dict[str, Any]]:
    maps = (
        _result_map(judge_1_artifact, "judge_1"),
        _result_map(judge_2_artifact, "judge_2"),
        _result_map(atomic_artifact, "atomic"),
    )
    manifest_ids = {row["sample_id"] for row in manifest}
    for label, mapped in zip(("judge_1", "judge_2", "atomic"), maps):
        if set(mapped) != manifest_ids:
            raise ValueError(f"{label}: sample_id set does not equal manifest")

    output: list[dict[str, Any]] = []
    for manifest_row in manifest:
        sample_id = manifest_row["sample_id"]
        j1, j2, atomic = (mapped[sample_id] for mapped in maps)
        for field in IDENTITY_FIELDS:
            expected = manifest_row[field]
            if field == "img_path":
                expected = _normal_path(expected)
            for label, item in (("judge_1", j1), ("judge_2", j2), ("atomic", atomic)):
                actual = _normal_path(item.get(field)) if field == "img_path" else item.get(field)
                if actual != expected:
                    raise ValueError(f"{label}: {field} differs for {sample_id}")

        score_1 = _probability(j1.get("normalized_yes_probability"), "judge_1_score_raw", sample_id)
        score_2 = _probability(j2.get("normalized_yes_probability"), "judge_2_score_raw", sample_id)
        question_count = atomic.get("atomic_question_count")
        invalid_count = atomic.get("atomic_invalid_count")
        failure_count = atomic.get("atomic_failure_count")
        if not all(isinstance(value, int) and not isinstance(value, bool) and value >= 0
                   for value in (question_count, invalid_count, failure_count)):
            raise ValueError(f"atomic counts are invalid for {sample_id}")
        atomic_failure = atomic.get("atomic_mean_raw") is None
        if atomic_failure:
            if atomic.get("atomic_min_raw") is not None or question_count != 0 or failure_count < 1:
                raise ValueError(f"atomic failure representation is inconsistent for {sample_id}")
            atomic_mean: float | str = ""
            atomic_min: float | str = ""
            coverage: str = ""
        else:
            atomic_mean = _probability(atomic.get("atomic_mean_raw"), "atomic_mean_raw", sample_id)
            atomic_min = _probability(atomic.get("atomic_min_raw"), "atomic_min_raw", sample_id)
            if question_count < 1 or atomic_min > atomic_mean:
                raise ValueError(f"atomic summary is inconsistent for {sample_id}")
            if not isinstance(atomic.get("coverage_pass"), bool):
                raise ValueError(f"atomic coverage_pass is not boolean for {sample_id}")
            coverage = str(atomic["coverage_pass"]).lower()
        output.append({
            "sample_id": sample_id,
            "prompt_group": manifest_row["prompt_group"],
            "generator": manifest_row["generator"],
            "img_path": _normal_path(manifest_row["img_path"]),
            "judge_1_model": judge_1_artifact["model_id"],
            "judge_1_revision": judge_1_artifact["revision"],
            "judge_1_score_raw": score_1,
            "judge_2_model": judge_2_artifact["model_id"],
            "judge_2_revision": judge_2_artifact["revision"],
            "judge_2_score_raw": score_2,
            "holistic_mean_raw_uncalibrated": (score_1 + score_2) / 2,
            "disagreement_raw_uncalibrated": abs(score_1 - score_2),
            "holistic_failure_judge_1": "false",
            "holistic_failure_judge_2": "false",
            "atomic_model": atomic_artifact["model_id"],
            "atomic_revision": atomic_artifact["revision"],
            "atomic_mean_raw": atomic_mean,
            "atomic_min_raw": atomic_min,
            "atomic_question_count": question_count,
            "atomic_invalid_count": invalid_count,
            "atomic_failure_count": failure_count,
            "atomic_failure": str(atomic_failure).lower(),
            "atomic_question_coverage_pass": coverage,
        })
    return output


def _git_info(repo: Path) -> dict[str, Any]:
    base = ["git", "-c", f"safe.directory={repo.as_posix()}", "-C", str(repo)]
    try:
        commit = subprocess.run(base + ["rev-parse", "HEAD"], check=True, capture_output=True,
                                text=True).stdout.strip()
        status = subprocess.run(base + ["status", "--porcelain"], check=True, capture_output=True,
                                text=True).stdout
        return {"commit": commit, "worktree_dirty": bool(status.strip())}
    except (OSError, subprocess.CalledProcessError):
        return {"commit": None, "worktree_dirty": None}


def write_frozen_bundle(
    *, manifest_path: Path, judge_1_path: Path, judge_2_path: Path,
    atomic_path: Path, questions_path: Path, validation_report_path: Path,
    output_path: Path, receipt_path: Path,
    expected_rows: int | None = 400,
) -> dict[str, Any]:
    # Inspect the manifest schema before trusting any downstream receipt so a
    # label-bearing input is rejected for the direct reason.
    manifest = load_manifest(manifest_path, expected_rows)
    validation_report = _json(validation_report_path)
    _validate_bundle_receipt(
        validation_report, manifest_path=manifest_path, questions_path=questions_path,
        judge_1_path=judge_1_path, judge_2_path=judge_2_path, atomic_path=atomic_path,
    )
    manifest_sha = sha256(manifest_path)
    artifacts = [_json(path) for path in (judge_1_path, judge_2_path, atomic_path)]
    for label, artifact in zip(("judge_1", "judge_2", "atomic"), artifacts):
        _lineage(artifact, manifest_sha, label)
    rows = build_rows(manifest, *artifacts)
    question_sha = artifacts[2].get("question_artifact_sha256")
    if not isinstance(question_sha, str) or len(question_sha) != 64:
        raise ValueError("atomic: valid question_artifact_sha256 is required")
    if question_sha != sha256(questions_path):
        raise ValueError("atomic: question_artifact_sha256 does not match supplied questions")

    # No output is created until every input, lineage, and validation receipt check passes.
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDNAMES, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)

    script_path = Path(__file__).resolve()
    repo = script_path.parent.parent
    receipt = {
        "schema_version": 1,
        "freeze_type": "label_free_raw_automatic_features",
        "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "human_labels_read": False,
        "rows": len(rows),
        "atomic_failure_rows": sum(row["atomic_failure"] == "true" for row in rows),
        "input_sha256": {
            "manifest": manifest_sha,
            "judge_1_holistic": sha256(judge_1_path),
            "judge_2_holistic": sha256(judge_2_path),
            "atomic": sha256(atomic_path),
            "questions": sha256(questions_path),
            "bundle_validation_report": sha256(validation_report_path),
        },
        "output_sha256": {"raw_features_csv": sha256(output_path)},
        "question_artifact_sha256": question_sha,
        "models": {
            "judge_1": {"model_id": artifacts[0]["model_id"], "revision": artifacts[0]["revision"]},
            "judge_2": {"model_id": artifacts[1]["model_id"], "revision": artifacts[1]["revision"]},
            "atomic": {"model_id": artifacts[2]["model_id"], "revision": artifacts[2]["revision"]},
        },
        "implementation": {
            "path": script_path.relative_to(repo).as_posix(),
            "sha256": sha256(script_path),
            "git": _git_info(repo),
        },
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--judge-1", type=Path, required=True)
    parser.add_argument("--judge-2", type=Path, required=True)
    parser.add_argument("--atomic", type=Path, required=True)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--validation-report", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, default=400)
    args = parser.parse_args()
    receipt = write_frozen_bundle(
        manifest_path=args.manifest, judge_1_path=args.judge_1,
        judge_2_path=args.judge_2, atomic_path=args.atomic,
        questions_path=args.questions, validation_report_path=args.validation_report,
        output_path=args.output, receipt_path=args.receipt,
        expected_rows=args.expected_rows,
    )
    print(f"wrote {args.output}: {receipt['rows']} rows; receipt={args.receipt}")


if __name__ == "__main__":
    main()
