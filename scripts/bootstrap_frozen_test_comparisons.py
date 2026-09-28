#!/usr/bin/env python3
"""Prompt-cluster bootstrap for preregistered frozen formal-test comparisons."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .bootstrap_audit_difference import bootstrap_differences
    from .evaluate_audit_selection import read_unique
    from .evaluate_frozen_test_selections import read_manifest_pools
    from .reveal_frozen_test_labels import validate_selection_freeze
except ImportError:
    from bootstrap_audit_difference import bootstrap_differences
    from evaluate_audit_selection import read_unique
    from evaluate_frozen_test_selections import read_manifest_pools
    from reveal_frozen_test_labels import validate_selection_freeze


PRIMARY_ERROR_THRESHOLD = 0.25
BOOTSTRAP_REPLICATES = 2000
BOOTSTRAP_SEED = 6910
COMPARISONS = (
    ("combined", "discrepancy"),
    ("combined", "disagreement"),
)


def run_bootstraps(
    *, feature_path: Path, manifest_path: Path, selection_freeze_path: Path,
    calibration_application_receipt_path: Path, label_path: Path,
    threshold: float = PRIMARY_ERROR_THRESHOLD,
    replicates: int = BOOTSTRAP_REPLICATES, seed: int = BOOTSTRAP_SEED,
) -> dict[str, Any]:
    # Complete the label-blind integrity check before opening label_path.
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

    outputs: dict[str, Any] = {}
    for pool_name, pool_ids in pools.items():
        pool_features = {sample_id: features[sample_id] for sample_id in pool_ids}
        pool_labels = {sample_id: labels[sample_id] for sample_id in pool_ids}
        budgets: dict[str, Any] = {}
        for budget_name, budget in frozen["pools"][pool_name]["budgets"].items():
            deterministic = budget["deterministic"]
            comparisons = {}
            for method_a, method_b in COMPARISONS:
                comparisons[f"{method_a}_vs_{method_b}"] = bootstrap_differences(
                    pool_features,
                    pool_labels,
                    set(deterministic[method_a]),
                    set(deterministic[method_b]),
                    threshold,
                    replicates,
                    seed,
                )
            budgets[budget_name] = {
                "budget": budget["budget"],
                "comparisons": comparisons,
            }
        outputs[pool_name] = {"rows": len(pool_ids), "budgets": budgets}
    return {
        "schema_version": 1,
        "analysis_type": "formal_test_prompt_cluster_paired_bootstrap",
        "selection_freeze_verified_before_labels_read": True,
        "primary_error_threshold": threshold,
        "replicates": replicates,
        "seed": seed,
        "comparisons": [f"{a}_vs_{b}" for a, b in COMPARISONS],
        "pools": outputs,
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
    result = run_bootstraps(
        feature_path=args.features, manifest_path=args.manifest,
        selection_freeze_path=args.selection_freeze,
        calibration_application_receipt_path=args.calibration_application_receipt,
        label_path=args.labels,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"wrote frozen formal-test bootstraps to {args.output}")


if __name__ == "__main__":
    main()
