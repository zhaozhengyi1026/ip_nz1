#!/usr/bin/env python3
"""Freeze every label-blind formal-test audit selection before label reveal."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from typing import Any

try:
    from .select_for_audit import read_rows, select
    from .validate_automatic_features import validate_rows
except ImportError:
    from select_for_audit import read_rows, select
    from validate_automatic_features import validate_rows


POOL_VALUES = ("test_seen_generators", "test_heldout_generator")
METHODS = ("disagreement", "complexity", "atomic_only", "discrepancy", "combined")
DEFAULT_BUDGET_FRACTIONS = (0.05, 0.10, 0.20)
DEFAULT_RANDOM_SEEDS = tuple(range(6910, 7010))
FORBIDDEN_MANIFEST_FIELDS = {
    "human_score_raw_1_5", "human_score_01", "human_total_score",
    "human_rater_count", "label", "error", "is_error",
}
ANALYSIS_IMPLEMENTATIONS = (
    "scripts/select_for_audit.py",
    "scripts/evaluate_audit_selection.py",
    "scripts/bootstrap_audit_difference.py",
    "scripts/evaluate_frozen_test_selections.py",
    "scripts/bootstrap_frozen_test_comparisons.py",
    "scripts/analyze_frozen_test_error_structure.py",
    "scripts/reveal_frozen_test_labels.py",
    "research/development_calibration_protocol_v1.md",
    "research/formal_test_analysis_protocol_v1.md",
)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_manifest(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = set(reader.fieldnames or [])
    required = {"sample_id", "experiment_pool"}
    if not rows or not required <= fields:
        raise ValueError(f"manifest must contain {sorted(required)}")
    leaked = FORBIDDEN_MANIFEST_FIELDS & fields
    if leaked or any("label" in field.lower() or field.lower().startswith("human_") for field in fields):
        raise ValueError("manifest contains forbidden human-label fields")
    ids = [row["sample_id"] for row in rows]
    if any(not sample_id for sample_id in ids) or len(ids) != len(set(ids)):
        raise ValueError("manifest sample_id values must be non-empty and unique")
    pools = {row["experiment_pool"] for row in rows}
    if pools != set(POOL_VALUES):
        raise ValueError(f"unexpected experiment pools: {sorted(pools)}")
    return rows


def id_digest(rows: list[dict[str, str]]) -> str:
    payload = "\n".join(row["sample_id"] for row in rows).encode("utf-8") + b"\n"
    return hashlib.sha256(payload).hexdigest()


def selected_ids(
    rows: list[dict[str, str]], method: str, budget: int, seed: int, alpha: float,
) -> list[str]:
    return [
        str(item["sample_id"])
        for item in select(rows, method, budget, seed=seed, alpha=alpha)
    ]


def freeze(
    *, feature_path: Path, manifest_path: Path, calibration_application_receipt_path: Path,
    budget_fractions: tuple[float, ...] = DEFAULT_BUDGET_FRACTIONS,
    random_seeds: tuple[int, ...] = DEFAULT_RANDOM_SEEDS,
    alpha: float = 0.25,
) -> dict[str, Any]:
    if not budget_fractions or any(not 0 < value <= 1 for value in budget_fractions):
        raise ValueError("budget fractions must be non-empty and in (0, 1]")
    if len(set(budget_fractions)) != len(budget_fractions):
        raise ValueError("budget fractions must be unique")
    if not random_seeds or len(set(random_seeds)) != len(random_seeds):
        raise ValueError("random seeds must be non-empty and unique")

    features = read_rows(feature_path)
    feature_validation = validate_rows(features)
    if feature_validation.get("valid") is not True:
        raise ValueError("automatic features failed calibrated-feature validation")
    application_receipt = json.loads(
        calibration_application_receipt_path.read_text(encoding="utf-8")
    )
    if (
        application_receipt.get("schema_version") != 1
        or application_receipt.get("application_type")
        != "frozen_development_calibration_to_label_free_test"
        or application_receipt.get("human_labels_read") is not False
        or application_receipt.get("rows") != len(features)
        or application_receipt.get("output_sha256") != sha256(feature_path)
    ):
        raise ValueError("invalid or mismatched frozen-calibration application receipt")
    manifest = read_manifest(manifest_path)
    feature_by_id = {row["sample_id"]: row for row in features}
    manifest_ids = {row["sample_id"] for row in manifest}
    if set(feature_by_id) != manifest_ids:
        raise ValueError(
            "feature/manifest sample ID mismatch: "
            f"missing={len(manifest_ids - set(feature_by_id))}, "
            f"extra={len(set(feature_by_id) - manifest_ids)}"
        )

    manifest_by_id = {row["sample_id"]: row for row in manifest}
    ordered = [feature_by_id[row["sample_id"]] for row in manifest]
    pool_rows = {
        "all": ordered,
        "seen_generators": [
            row for row in ordered
            if manifest_by_id[row["sample_id"]]["experiment_pool"] == "test_seen_generators"
        ],
        "heldout_generator": [
            row for row in ordered
            if manifest_by_id[row["sample_id"]]["experiment_pool"] == "test_heldout_generator"
        ],
    }
    frozen_pools: dict[str, Any] = {}
    for pool_name, rows in pool_rows.items():
        budgets: dict[str, Any] = {}
        for fraction in budget_fractions:
            budget = max(1, math.ceil(len(rows) * fraction))
            key = f"b{round(fraction * 100):02d}"
            deterministic = {
                method: selected_ids(rows, method, budget, seed=6910, alpha=alpha)
                for method in METHODS
            }
            random = {
                str(seed): selected_ids(rows, "random", budget, seed=seed, alpha=alpha)
                for seed in random_seeds
            }
            budgets[key] = {
                "budget_fraction_requested": fraction,
                "budget": budget,
                "budget_fraction_actual": budget / len(rows),
                "deterministic": deterministic,
                "random": random,
            }
        frozen_pools[pool_name] = {
            "rows": len(rows),
            "ordered_sample_ids_sha256": id_digest(rows),
            "budgets": budgets,
        }

    repository_root = Path(__file__).resolve().parents[1]
    analysis_hashes = {}
    for relative in ANALYSIS_IMPLEMENTATIONS:
        path = repository_root / relative
        if not path.is_file():
            raise ValueError(f"required frozen analysis implementation is missing: {relative}")
        analysis_hashes[relative] = sha256(path)
    return {
        "schema_version": 1,
        "freeze_type": "formal_test_label_blind_audit_selections",
        "human_labels_read": False,
        "feature_rows": len(features),
        "manifest_rows": len(manifest),
        "input_sha256": {
            "automatic_features": sha256(feature_path),
            "manifest": sha256(manifest_path),
            "calibration_application_receipt": sha256(calibration_application_receipt_path),
        },
        "feature_validation": feature_validation,
        "methods": list(METHODS),
        "combined_alpha": alpha,
        "random_seeds": list(random_seeds),
        "atomic_failure_policy": "proportional_atomic_failure_stratum_v1",
        "analysis_implementation_sha256": analysis_hashes,
        "pools": frozen_pools,
        "implementation_sha256": sha256(Path(__file__).resolve()),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--features", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--calibration-application-receipt", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--expected-rows", type=int, default=2600)
    args = parser.parse_args()
    result = freeze(
        feature_path=args.features, manifest_path=args.manifest,
        calibration_application_receipt_path=args.calibration_application_receipt,
    )
    if result["feature_rows"] != args.expected_rows:
        raise ValueError(
            f"feature table has {result['feature_rows']} rows; expected {args.expected_rows}"
        )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(f"froze selections for {result['feature_rows']} rows to {args.output}")


if __name__ == "__main__":
    main()
