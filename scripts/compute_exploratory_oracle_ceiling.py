#!/usr/bin/env python3
"""Compute a post-reveal, non-deployable oracle audit ceiling without row output."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

try:
    from .evaluate_audit_selection import number, read_unique
    from .evaluate_frozen_test_selections import ERROR_THRESHOLDS, read_manifest_pools
    from .reveal_frozen_test_labels import validate_selection_freeze
except ImportError:
    from evaluate_audit_selection import number, read_unique
    from evaluate_frozen_test_selections import ERROR_THRESHOLDS, read_manifest_pools
    from reveal_frozen_test_labels import validate_selection_freeze


def compute(*, feature_path: Path, manifest_path: Path, label_path: Path,
            freeze_path: Path, application_receipt_path: Path) -> dict[str, Any]:
    frozen = validate_selection_freeze(
        selection_freeze_path=freeze_path, feature_path=feature_path,
        manifest_path=manifest_path,
        calibration_application_receipt_path=application_receipt_path,
    )
    features, labels = read_unique(feature_path), read_unique(label_path)
    pools = read_manifest_pools(manifest_path)
    if set(features) != pools["all"] or set(labels) != pools["all"]:
        raise ValueError("features, labels, and manifest must contain identical sample IDs")
    errors = {
        sample_id: abs(number(row, "audited_score") - number(labels[sample_id], "human_score_01"))
        for sample_id, row in features.items()
    }
    output_pools = {}
    for pool_name, ids in pools.items():
        ordered = sorted(ids, key=lambda sample_id: (-errors[sample_id], sample_id))
        total_mass = sum(errors[sample_id] for sample_id in ids)
        budgets = {}
        for budget_name, frozen_budget in frozen["pools"][pool_name]["budgets"].items():
            budget = int(frozen_budget["budget"]); chosen = ordered[:budget]
            metrics = {}
            for threshold in ERROR_THRESHOLDS:
                events = sum(errors[sample_id] > threshold for sample_id in ids)
                captured = sum(errors[sample_id] > threshold for sample_id in chosen)
                metrics[f"error_{threshold:g}"] = {
                    "error_threshold": threshold, "error_events": events,
                    "captured_error_events": captured,
                    "error_recall": captured / events if events else None,
                    "precision": captured / budget if budget else None,
                }
            captured_mass = sum(errors[sample_id] for sample_id in chosen)
            budgets[budget_name] = {
                "budget": budget, "budget_fraction": budget / len(ids),
                "ranking": "descending_true_absolute_error_then_sample_id",
                "captured_error_mass_fraction": captured_mass / total_mass if total_mass else None,
                "threshold_metrics": metrics,
            }
        output_pools[pool_name] = {"rows": len(ids), "budgets": budgets}
    return {
        "schema_version": 1,
        "analysis_status": "exploratory_post_reveal_non_deployable_oracle_ceiling",
        "selection_freeze_verified_before_labels_read": True,
        "contains_row_level_labels_or_ids": False,
        "warning": "Not in the prereveal formal analysis protocol; descriptive upper bound only.",
        "pools": output_pools,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("features", "manifest", "labels", "freeze", "application-receipt", "output"):
        parser.add_argument(f"--{name}", type=Path, required=True)
    args = parser.parse_args()
    result = compute(feature_path=args.features, manifest_path=args.manifest,
                     label_path=args.labels, freeze_path=args.freeze,
                     application_receipt_path=args.application_receipt)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
