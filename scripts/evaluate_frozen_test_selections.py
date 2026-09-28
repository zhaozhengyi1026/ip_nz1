#!/usr/bin/env python3
"""Evaluate an exactly verified formal-test selection freeze after label reveal."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from pathlib import Path
from typing import Any

try:
    from .evaluate_audit_selection import evaluate, read_unique
    from .reveal_frozen_test_labels import validate_selection_freeze
except ImportError:
    from evaluate_audit_selection import evaluate, read_unique
    from reveal_frozen_test_labels import validate_selection_freeze


ERROR_THRESHOLDS = (0.25, 0.125, 0.20)
AGREEMENT_THRESHOLDS = (0.10, 0.05, 0.20)
METRICS = (
    "error_recall", "precision", "captured_error_mass_fraction",
    "unselected_mean_error", "common_error_recall",
)


def quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower, upper = math.floor(position), math.ceil(position)
    if lower == upper:
        return ordered[lower]
    weight = position - lower
    return ordered[lower] * (1 - weight) + ordered[upper] * weight


def summarize(rows: list[dict[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for metric in METRICS:
        values = [float(row[metric]) for row in rows if row.get(metric) is not None]
        result[metric] = {
            "mean": statistics.fmean(values) if values else None,
            "sample_std": statistics.stdev(values) if len(values) > 1 else 0.0 if values else None,
            "min": min(values) if values else None,
            "max": max(values) if values else None,
            "q025": quantile(values, 0.025) if values else None,
            "q975": quantile(values, 0.975) if values else None,
            "valid_seeds": len(values),
        }
    return result


def selection_index(ids: list[str]) -> dict[str, dict[str, str]]:
    if any(not isinstance(sample_id, str) or not sample_id for sample_id in ids):
        raise ValueError("selection contains an invalid sample ID")
    if len(ids) != len(set(ids)):
        raise ValueError("selection contains duplicate sample IDs")
    return {sample_id: {"sample_id": sample_id} for sample_id in ids}


def read_manifest_pools(path: Path) -> dict[str, set[str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    by_pool = {
        "seen_generators": {
            row["sample_id"] for row in rows
            if row["experiment_pool"] == "test_seen_generators"
        },
        "heldout_generator": {
            row["sample_id"] for row in rows
            if row["experiment_pool"] == "test_heldout_generator"
        },
    }
    by_pool["all"] = by_pool["seen_generators"] | by_pool["heldout_generator"]
    if len(by_pool["all"]) != len(rows):
        raise ValueError("manifest has duplicate IDs or unexpected experiment pools")
    return by_pool


def evaluate_frozen(
    *, feature_path: Path, manifest_path: Path, selection_freeze_path: Path,
    calibration_application_receipt_path: Path, label_path: Path,
    error_thresholds: tuple[float, ...] = ERROR_THRESHOLDS,
    agreement_thresholds: tuple[float, ...] = AGREEMENT_THRESHOLDS,
) -> dict[str, Any]:
    # This must finish before label_path is opened.
    frozen = validate_selection_freeze(
        selection_freeze_path=selection_freeze_path,
        feature_path=feature_path,
        manifest_path=manifest_path,
        calibration_application_receipt_path=calibration_application_receipt_path,
    )
    features = read_unique(feature_path)
    labels = read_unique(label_path)
    pools = read_manifest_pools(manifest_path)
    if set(features) != pools["all"] or set(labels) != pools["all"]:
        raise ValueError("features, labels, and manifest must contain identical sample IDs")

    output_pools: dict[str, Any] = {}
    for pool_name, pool_ids in pools.items():
        pool_features = {sample_id: features[sample_id] for sample_id in pool_ids}
        pool_labels = {sample_id: labels[sample_id] for sample_id in pool_ids}
        frozen_pool = frozen["pools"][pool_name]
        if frozen_pool["rows"] != len(pool_ids):
            raise ValueError(f"frozen pool size mismatch for {pool_name}")
        budget_outputs: dict[str, Any] = {}
        for budget_name, budget in frozen_pool["budgets"].items():
            configurations: dict[str, Any] = {}
            for error_threshold in error_thresholds:
                for agreement_threshold in agreement_thresholds:
                    config_name = f"error_{error_threshold:g}__agreement_{agreement_threshold:g}"
                    deterministic = {
                        method: evaluate(
                            pool_features, pool_labels, selection_index(ids),
                            error_threshold, agreement_threshold,
                        )
                        for method, ids in budget["deterministic"].items()
                    }
                    per_seed = [
                        {
                            "seed": int(seed),
                            **evaluate(
                                pool_features, pool_labels, selection_index(ids),
                                error_threshold, agreement_threshold,
                            ),
                        }
                        for seed, ids in budget["random"].items()
                    ]
                    configurations[config_name] = {
                        "error_threshold": error_threshold,
                        "agreement_threshold": agreement_threshold,
                        "deterministic": deterministic,
                        "random": {"summary": summarize(per_seed), "per_seed": per_seed},
                    }
            budget_outputs[budget_name] = {
                "budget": budget["budget"],
                "budget_fraction_actual": budget["budget_fraction_actual"],
                "configurations": configurations,
            }
        output_pools[pool_name] = {"rows": len(pool_ids), "budgets": budget_outputs}
    return {
        "schema_version": 1,
        "evaluation_type": "formal_test_frozen_selection_evaluation",
        "selection_freeze_verified_before_labels_read": True,
        "error_thresholds": list(error_thresholds),
        "agreement_thresholds": list(agreement_thresholds),
        "pools": output_pools,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--selection-freeze", type=Path, required=True)
    parser.add_argument("--calibration-application-receipt", type=Path, required=True)
    parser.add_argument("--labels", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = evaluate_frozen(
        feature_path=args.features, manifest_path=args.manifest,
        selection_freeze_path=args.selection_freeze,
        calibration_application_receipt_path=args.calibration_application_receipt,
        label_path=args.labels,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"wrote frozen-selection evaluation to {args.output}")


if __name__ == "__main__":
    main()
