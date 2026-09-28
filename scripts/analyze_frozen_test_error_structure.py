#!/usr/bin/env python3
"""Analyze agreement-region and common-error structure after frozen label reveal."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
from collections import defaultdict
from pathlib import Path
from typing import Any

try:
    from .evaluate_audit_selection import number, read_unique
    from .evaluate_frozen_test_selections import (
        AGREEMENT_THRESHOLDS, ERROR_THRESHOLDS, read_manifest_pools,
    )
    from .reveal_frozen_test_labels import validate_selection_freeze
except ImportError:
    from evaluate_audit_selection import number, read_unique
    from evaluate_frozen_test_selections import (
        AGREEMENT_THRESHOLDS, ERROR_THRESHOLDS, read_manifest_pools,
    )
    from reveal_frozen_test_labels import validate_selection_freeze


def mean(values: list[float]) -> float | None:
    return statistics.fmean(values) if values else None


def average_ranks(values: list[float]) -> list[float]:
    order = sorted(range(len(values)), key=values.__getitem__)
    ranks = [0.0] * len(values)
    start = 0
    while start < len(order):
        end = start + 1
        while end < len(order) and values[order[end]] == values[order[start]]:
            end += 1
        rank = (start + end - 1) / 2
        for position in range(start, end):
            ranks[order[position]] = rank
        start = end
    return ranks


def pearson(x: list[float], y: list[float]) -> float | None:
    if len(x) != len(y) or len(x) < 2:
        return None
    x_mean, y_mean = statistics.fmean(x), statistics.fmean(y)
    numerator = sum((a - x_mean) * (b - y_mean) for a, b in zip(x, y))
    x_ss = sum((a - x_mean) ** 2 for a in x)
    y_ss = sum((b - y_mean) ** 2 for b in y)
    denominator = math.sqrt(x_ss * y_ss)
    return numerator / denominator if denominator else None


def row_values(
    features: dict[str, dict[str, str]], labels: dict[str, dict[str, str]], ids: set[str],
) -> dict[str, dict[str, float]]:
    values = {}
    for sample_id in ids:
        row = features[sample_id]
        y = number(labels[sample_id], "human_score_01")
        s1, s2 = number(row, "judge_1_score"), number(row, "judge_2_score")
        audited = number(row, "audited_score")
        values[sample_id] = {
            "y": y, "s1": s1, "s2": s2, "audited": audited,
            "disagreement": abs(s1 - s2), "error": abs(audited - y),
        }
    return values


def configuration(
    values: dict[str, dict[str, float]], error_threshold: float,
    agreement_threshold: float, disagreement_selection: set[str],
) -> dict[str, Any]:
    ids = set(values)
    error_ids = {sample_id for sample_id, row in values.items() if row["error"] > error_threshold}
    agreement_ids = {
        sample_id for sample_id, row in values.items()
        if row["disagreement"] <= agreement_threshold
    }
    agreement_errors = error_ids & agreement_ids
    common_errors = {
        sample_id for sample_id in agreement_ids
        if abs(values[sample_id]["s1"] - values[sample_id]["y"]) > error_threshold
        and abs(values[sample_id]["s2"] - values[sample_id]["y"]) > error_threshold
        and (
            (values[sample_id]["s1"] - values[sample_id]["y"])
            * (values[sample_id]["s2"] - values[sample_id]["y"])
        ) > 0
    }
    captured_common = common_errors & disagreement_selection
    missed_common = common_errors - disagreement_selection
    total_error_mass = sum(row["error"] for row in values.values())
    agreement_error_mass = sum(values[sample_id]["error"] for sample_id in agreement_ids)
    return {
        "pool_size": len(ids),
        "error_events": len(error_ids),
        "agreement_region_size": len(agreement_ids),
        "agreement_region_fraction": len(agreement_ids) / len(ids) if ids else None,
        "agreement_region_error_events": len(agreement_errors),
        "agreement_region_error_rate": (
            len(agreement_errors) / len(agreement_ids) if agreement_ids else None
        ),
        "fraction_of_all_error_events_in_agreement_region": (
            len(agreement_errors) / len(error_ids) if error_ids else None
        ),
        "agreement_region_mean_absolute_error": mean(
            [values[sample_id]["error"] for sample_id in agreement_ids]
        ),
        "disagreement_region_mean_absolute_error": mean(
            [values[sample_id]["error"] for sample_id in ids - agreement_ids]
        ),
        "agreement_region_error_mass_fraction": (
            agreement_error_mass / total_error_mass if total_error_mass else None
        ),
        "common_error_events": len(common_errors),
        "common_error_fraction_of_all_errors": (
            len(common_errors) / len(error_ids) if error_ids else None
        ),
        "disagreement_selection_budget": len(disagreement_selection),
        "common_errors_captured_by_disagreement_selection": len(captured_common),
        "common_errors_missed_by_disagreement_selection": len(missed_common),
        "common_error_recall_of_disagreement_selection": (
            len(captured_common) / len(common_errors) if common_errors else None
        ),
    }


def analyze(
    *, feature_path: Path, manifest_path: Path, selection_freeze_path: Path,
    calibration_application_receipt_path: Path, label_path: Path,
) -> dict[str, Any]:
    frozen = validate_selection_freeze(
        selection_freeze_path=selection_freeze_path,
        feature_path=feature_path,
        manifest_path=manifest_path,
        calibration_application_receipt_path=calibration_application_receipt_path,
    )
    features, labels = read_unique(feature_path), read_unique(label_path)
    pools = read_manifest_pools(manifest_path)
    if set(features) != pools["all"] or set(labels) != pools["all"]:
        raise ValueError("features, labels, and manifest must contain identical sample IDs")
    with manifest_path.open(newline="", encoding="utf-8-sig") as handle:
        manifest = {row["sample_id"]: row for row in csv.DictReader(handle)}

    output_pools = {}
    for pool_name, ids in pools.items():
        values = row_values(features, labels, ids)
        disagreement = [row["disagreement"] for row in values.values()]
        errors = [row["error"] for row in values.values()]
        configs = {}
        frozen_b10 = frozen["pools"][pool_name]["budgets"]["b10"]
        disagreement_selection = set(frozen_b10["deterministic"]["disagreement"])
        for error_threshold in ERROR_THRESHOLDS:
            for agreement_threshold in AGREEMENT_THRESHOLDS:
                key = f"error_{error_threshold:g}__agreement_{agreement_threshold:g}"
                configs[key] = configuration(
                    values, error_threshold, agreement_threshold, disagreement_selection
                )
        generators: dict[str, list[str]] = defaultdict(list)
        for sample_id in ids:
            generators[manifest[sample_id]["generator"]].append(sample_id)
        generator_slices = {}
        for generator, generator_ids in sorted(generators.items()):
            generator_values = {sample_id: values[sample_id] for sample_id in generator_ids}
            primary = configuration(generator_values, 0.25, 0.10, set())
            generator_slices[generator] = {
                key: value for key, value in primary.items()
                if not key.startswith("disagreement_selection")
                and "captured_by_disagreement" not in key
                and "missed_by_disagreement" not in key
                and "recall_of_disagreement" not in key
            }
        output_pools[pool_name] = {
            "rows": len(ids),
            "unique_prompt_groups": len({manifest[sample_id]["prompt_group"] for sample_id in ids}),
            "pearson_disagreement_vs_absolute_error": pearson(disagreement, errors),
            "spearman_disagreement_vs_absolute_error": pearson(
                average_ranks(disagreement), average_ranks(errors)
            ),
            "configurations": configs,
            "primary_generator_slices": generator_slices,
        }
    return {
        "schema_version": 1,
        "analysis_type": "formal_test_agreement_and_common_error_structure",
        "selection_freeze_verified_before_labels_read": True,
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
    result = analyze(
        feature_path=args.features, manifest_path=args.manifest,
        selection_freeze_path=args.selection_freeze,
        calibration_application_receipt_path=args.calibration_application_receipt,
        label_path=args.labels,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"wrote frozen formal-test error-structure analysis to {args.output}")


if __name__ == "__main__":
    main()
