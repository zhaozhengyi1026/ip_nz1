#!/usr/bin/env python3
"""Fit development-only calibrators and emit a label-free selector table."""

from __future__ import annotations

import argparse
import bisect
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any, Callable


IDENTITY_FIELDS = ("sample_id", "prompt_group", "generator", "img_path")
OUTPUT_FIELDS = (
    *IDENTITY_FIELDS,
    "judge_1_model", "judge_1_revision", "judge_1_score_raw", "judge_1_score",
    "judge_2_model", "judge_2_revision", "judge_2_score_raw", "judge_2_score",
    "audited_score", "disagreement", "holistic_failure_judge_1",
    "holistic_failure_judge_2", "atomic_model", "atomic_revision", "atomic_mean_raw",
    "atomic_min_raw", "atomic_score", "atomic_risk", "discrepancy",
    "discrepancy_overestimate", "complexity", "atomic_question_count",
    "atomic_invalid_count", "atomic_failure_count", "atomic_failure",
    "atomic_question_coverage_pass",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def _float(value: Any, field: str, sample_id: str) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError) as error:
        raise ValueError(f"{field} for {sample_id} is not numeric") from error
    if not math.isfinite(number) or not 0 <= number <= 1:
        raise ValueError(f"{field} for {sample_id} must be a finite value in [0, 1]")
    return number


def _bool(value: Any, field: str, sample_id: str) -> bool:
    normalized = str(value).strip().lower()
    if normalized not in {"true", "false"}:
        raise ValueError(f"{field} for {sample_id} must be true or false")
    return normalized == "true"


def _read_csv(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        return list(csv.DictReader(handle))


def load_inputs(
    raw_path: Path, labels_path: Path, expected_rows: int | None,
) -> tuple[list[dict[str, str]], dict[str, float]]:
    raw = _read_csv(raw_path)
    labels = _read_csv(labels_path)
    if expected_rows is not None and len(raw) != expected_rows:
        raise ValueError(f"raw feature table has {len(raw)} rows; expected {expected_rows}")
    if not raw or not labels:
        raise ValueError("raw features and development labels must be non-empty")
    raw_ids = [row.get("sample_id", "") for row in raw]
    label_ids = [row.get("sample_id", "") for row in labels]
    if any(not item for item in raw_ids + label_ids):
        raise ValueError("sample_id values must be non-empty")
    if len(raw_ids) != len(set(raw_ids)) or len(label_ids) != len(set(label_ids)):
        raise ValueError("sample_id values must be unique in each input")
    if set(raw_ids) != set(label_ids):
        raise ValueError("raw features and development labels must have identical sample IDs")
    targets = {
        row["sample_id"]: _float(row.get("human_score_01"), "human_score_01", row["sample_id"])
        for row in labels
    }
    return raw, targets


def fit_isotonic(xs: list[float], ys: list[float]) -> dict[str, Any]:
    points: dict[float, list[float]] = {}
    for x, y in zip(xs, ys):
        points.setdefault(x, []).append(y)
    blocks: list[dict[str, Any]] = []
    for x in sorted(points):
        values = points[x]
        blocks.append({"xs": [x], "weight": len(values), "mean": sum(values) / len(values)})
        while len(blocks) >= 2 and blocks[-2]["mean"] > blocks[-1]["mean"]:
            right, left = blocks.pop(), blocks.pop()
            weight = left["weight"] + right["weight"]
            blocks.append({
                "xs": left["xs"] + right["xs"],
                "weight": weight,
                "mean": (left["mean"] * left["weight"] + right["mean"] * right["weight"])
                / weight,
            })
    fitted: dict[float, float] = {}
    for block in blocks:
        for x in block["xs"]:
            fitted[x] = block["mean"]
    thresholds = sorted(fitted)
    return {
        "method": "isotonic",
        "x_thresholds": thresholds,
        "y_thresholds": [fitted[x] for x in thresholds],
    }


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-value)
        return 1 / (1 + z)
    z = math.exp(value)
    return z / (1 + z)


def fit_logistic(xs: list[float], ys: list[float]) -> dict[str, Any]:
    mean = min(max(sum(ys) / len(ys), 1e-6), 1 - 1e-6)
    intercept, slope = math.log(mean / (1 - mean)), 0.0
    ridge = 1e-8
    for _ in range(100):
        probabilities = [_sigmoid(intercept + slope * x) for x in xs]
        weights = [max(p * (1 - p), 1e-9) for p in probabilities]
        g0 = sum(p - y for p, y in zip(probabilities, ys))
        g1 = sum((p - y) * x for p, y, x in zip(probabilities, ys, xs)) + ridge * slope
        h00 = sum(weights) + ridge
        h01 = sum(w * x for w, x in zip(weights, xs))
        h11 = sum(w * x * x for w, x in zip(weights, xs)) + ridge
        determinant = h00 * h11 - h01 * h01
        if abs(determinant) < 1e-14:
            break
        step_intercept = (h11 * g0 - h01 * g1) / determinant
        step_slope = (-h01 * g0 + h00 * g1) / determinant
        intercept -= step_intercept
        slope = max(0.0, slope - step_slope)
        if max(abs(step_intercept), abs(step_slope)) < 1e-10:
            break
    return {"method": "logistic", "intercept": intercept, "slope": slope}


def predict(model: dict[str, Any], value: float) -> float:
    if model["method"] == "logistic":
        return _sigmoid(model["intercept"] + model["slope"] * value)
    xs, ys = model["x_thresholds"], model["y_thresholds"]
    if value <= xs[0]:
        return ys[0]
    if value >= xs[-1]:
        return ys[-1]
    right = bisect.bisect_right(xs, value)
    left = right - 1
    if xs[right] == xs[left]:
        return ys[left]
    fraction = (value - xs[left]) / (xs[right] - xs[left])
    return ys[left] + fraction * (ys[right] - ys[left])


FITTERS: dict[str, Callable[[list[float], list[float]], dict[str, Any]]] = {
    "isotonic": fit_isotonic,
    "logistic": fit_logistic,
}


def _fold(sample_id: str, folds: int, seed: int) -> int:
    token = hashlib.sha256(f"{seed}:{sample_id}".encode()).digest()
    return int.from_bytes(token[:8], "big") % folds


def select_calibrator(
    sample_ids: list[str], xs: list[float], ys: list[float], folds: int, seed: int,
) -> tuple[dict[str, Any], dict[str, Any]]:
    assignments = [_fold(sample_id, folds, seed) for sample_id in sample_ids]
    metrics: dict[str, Any] = {}
    for method, fitter in FITTERS.items():
        predictions: list[float] = [math.nan] * len(xs)
        fold_counts: list[int] = []
        for fold in range(folds):
            train = [index for index, value in enumerate(assignments) if value != fold]
            held = [index for index, value in enumerate(assignments) if value == fold]
            if not train or not held:
                raise ValueError("deterministic calibration fold is empty")
            model = fitter([xs[i] for i in train], [ys[i] for i in train])
            for index in held:
                predictions[index] = predict(model, xs[index])
            fold_counts.append(len(held))
        squared = [(p - y) ** 2 for p, y in zip(predictions, ys)]
        absolute = [abs(p - y) for p, y in zip(predictions, ys)]
        metrics[method] = {
            "rmse": math.sqrt(sum(squared) / len(squared)),
            "mae": sum(absolute) / len(absolute),
            "fold_counts": fold_counts,
        }
    chosen = min(FITTERS, key=lambda name: (metrics[name]["rmse"], metrics[name]["mae"], name))
    final_model = FITTERS[chosen](xs, ys)
    return final_model, {"chosen_method": chosen, "candidates": metrics, "rows": len(xs)}


def calibrate(
    raw: list[dict[str, str]], targets: dict[str, float], folds: int, seed: int,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    channels: dict[str, tuple[list[str], list[float], list[float]]] = {}
    for name, field in (
        ("judge_1", "judge_1_score_raw"),
        ("judge_2", "judge_2_score_raw"),
        ("atomic", "atomic_mean_raw"),
    ):
        selected = [row for row in raw if name != "atomic" or not _bool(row.get("atomic_failure"), "atomic_failure", row["sample_id"])]
        channels[name] = (
            [row["sample_id"] for row in selected],
            [_float(row.get(field), field, row["sample_id"]) for row in selected],
            [targets[row["sample_id"]] for row in selected],
        )
    models: dict[str, dict[str, Any]] = {}
    reports: dict[str, Any] = {}
    for name, (ids, xs, ys) in channels.items():
        models[name], reports[name] = select_calibrator(ids, xs, ys, folds, seed)

    output: list[dict[str, Any]] = []
    for row in raw:
        sample_id = row["sample_id"]
        j1 = predict(models["judge_1"], _float(row["judge_1_score_raw"], "judge_1_score_raw", sample_id))
        j2 = predict(models["judge_2"], _float(row["judge_2_score_raw"], "judge_2_score_raw", sample_id))
        audited = (j1 + j2) / 2
        failed = _bool(row.get("atomic_failure"), "atomic_failure", sample_id)
        calibrated: dict[str, Any] = {
            field: row.get(field, "") for field in OUTPUT_FIELDS
        }
        calibrated.update({
            "judge_1_score": j1,
            "judge_2_score": j2,
            "audited_score": audited,
            "disagreement": abs(j1 - j2),
        })
        if failed:
            for field in ("atomic_score", "atomic_risk", "discrepancy", "discrepancy_overestimate", "complexity"):
                calibrated[field] = ""
        else:
            atomic = predict(models["atomic"], _float(row["atomic_mean_raw"], "atomic_mean_raw", sample_id))
            calibrated.update({
                "atomic_score": atomic,
                "atomic_risk": 1 - atomic,
                "discrepancy": abs(audited - atomic),
                "discrepancy_overestimate": max(audited - atomic, 0),
                "complexity": int(row["atomic_question_count"]),
            })
        output.append(calibrated)
    return output, {"folds": folds, "seed": seed, "channels": reports, "models": models}


def write_calibrated_bundle(
    *, raw_path: Path, labels_path: Path, output_path: Path, receipt_path: Path,
    folds: int = 5, seed: int = 6910, expected_rows: int | None = 400,
) -> dict[str, Any]:
    if folds < 2:
        raise ValueError("folds must be at least 2")
    raw, targets = load_inputs(raw_path, labels_path, expected_rows)
    rows, calibration = calibrate(raw, targets, folds, seed)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    receipt = {
        "schema_version": 1,
        "calibration_type": "development_only_oof_model_selection",
        "human_labels_read": True,
        "human_labels_written_to_features": False,
        "rows": len(rows),
        "atomic_failure_rows": sum(_bool(row["atomic_failure"], "atomic_failure", row["sample_id"]) for row in raw),
        "input_sha256": {"raw_features": sha256(raw_path), "development_labels": sha256(labels_path)},
        "output_sha256": {"calibrated_features": sha256(output_path)},
        "calibration": calibration,
        "implementation_sha256": sha256(Path(__file__).resolve()),
    }
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return receipt


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--raw-features", type=Path, required=True)
    parser.add_argument("--development-labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--receipt", type=Path, required=True)
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=6910)
    parser.add_argument("--expected-rows", type=int, default=400)
    args = parser.parse_args()
    receipt = write_calibrated_bundle(
        raw_path=args.raw_features, labels_path=args.development_labels,
        output_path=args.output, receipt_path=args.receipt,
        folds=args.folds, seed=args.seed, expected_rows=args.expected_rows,
    )
    print(f"wrote {args.output}: {receipt['rows']} rows; receipt={args.receipt}")


if __name__ == "__main__":
    main()
