#!/usr/bin/env python3
"""Export publication-friendly CSV tables from aggregate formal-test JSON only."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path
from typing import Any


PRIMARY_CONFIGURATION = "error_0.25__agreement_0.1"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_object(path: Path) -> dict[str, Any]:
    value = json.loads(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"artifact root must be an object: {path}")
    if value.get("selection_freeze_verified_before_labels_read") is not True:
        raise ValueError(f"artifact does not verify the prereveal selection freeze: {path}")
    return value


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        raise ValueError(f"refusing to write an empty table: {path}")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def selection_rows(artifact: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for pool, pool_value in artifact["pools"].items():
        for budget_name, budget_value in pool_value["budgets"].items():
            config = budget_value["configurations"][PRIMARY_CONFIGURATION]
            for method, result in config["deterministic"].items():
                rows.append({
                    "pool": pool, "budget_name": budget_name,
                    "budget": result["budget"], "budget_fraction": result["budget_fraction"],
                    "method": method, "error_threshold": result["error_threshold"],
                    "agreement_threshold": result["agreement_threshold"],
                    "error_events": result["error_events"],
                    "captured_error_events": result["captured_error_events"],
                    "error_recall": result["error_recall"], "precision": result["precision"],
                    "captured_error_mass_fraction": result["captured_error_mass_fraction"],
                    "common_error_recall": result["common_error_recall"],
                })
            random = config["random"]["summary"]
            rows.append({
                "pool": pool, "budget_name": budget_name,
                "budget": budget_value["budget"],
                "budget_fraction": budget_value["budget_fraction_actual"],
                "method": "random_100_seed_mean", "error_threshold": config["error_threshold"],
                "agreement_threshold": config["agreement_threshold"],
                "error_events": next(iter(config["deterministic"].values()))["error_events"],
                "captured_error_events": "", "error_recall": random["error_recall"]["mean"],
                "precision": random["precision"]["mean"],
                "captured_error_mass_fraction": random["captured_error_mass_fraction"]["mean"],
                "common_error_recall": random["common_error_recall"]["mean"],
            })
    return rows


def bootstrap_rows(artifact: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for pool, pool_value in artifact["pools"].items():
        for budget_name, budget_value in pool_value["budgets"].items():
            for comparison, result in budget_value["comparisons"].items():
                for metric, values in result["metrics"].items():
                    rows.append({
                        "pool": pool, "budget_name": budget_name,
                        "budget": budget_value["budget"], "comparison": comparison,
                        "metric": metric, "method_a": values["method_a"],
                        "method_b": values["method_b"],
                        "difference_a_minus_b": values["difference_a_minus_b"],
                        "ci95_low": values["ci95_low"], "ci95_high": values["ci95_high"],
                        "cluster_unit": result["cluster_unit"],
                        "cluster_count": result["cluster_count"],
                        "replicates": result["replicates"], "seed": result["seed"],
                    })
    return rows


def sensitivity_rows(artifact: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for pool, pool_value in artifact["pools"].items():
        for budget_name, budget_value in pool_value["budgets"].items():
            for config_name, config in budget_value["configurations"].items():
                for method, result in config["deterministic"].items():
                    rows.append({
                        "pool": pool, "budget_name": budget_name,
                        "budget": result["budget"], "budget_fraction": result["budget_fraction"],
                        "configuration": config_name, "method": method,
                        "error_threshold": config["error_threshold"],
                        "agreement_threshold": config["agreement_threshold"],
                        "error_events": result["error_events"],
                        "error_recall": result["error_recall"], "precision": result["precision"],
                        "captured_error_mass_fraction": result["captured_error_mass_fraction"],
                        "unselected_mean_error": result["unselected_mean_error"],
                        "common_error_events": result["common_error_events"],
                        "common_error_recall": result["common_error_recall"],
                    })
                random = config["random"]["summary"]
                exemplar = next(iter(config["deterministic"].values()))
                rows.append({
                    "pool": pool, "budget_name": budget_name,
                    "budget": budget_value["budget"], "budget_fraction": budget_value["budget_fraction_actual"],
                    "configuration": config_name, "method": "random_100_seed_mean",
                    "error_threshold": config["error_threshold"], "agreement_threshold": config["agreement_threshold"],
                    "error_events": exemplar["error_events"], "error_recall": random["error_recall"]["mean"],
                    "precision": random["precision"]["mean"],
                    "captured_error_mass_fraction": random["captured_error_mass_fraction"]["mean"],
                    "unselected_mean_error": random["unselected_mean_error"]["mean"],
                    "common_error_events": exemplar["common_error_events"],
                    "common_error_recall": random["common_error_recall"]["mean"],
                })
    return rows


def generator_rows(artifact: dict[str, Any]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for pool, pool_value in artifact["pools"].items():
        for generator, values in pool_value["primary_generator_slices"].items():
            rows.append({"pool": pool, "generator": generator, **values})
    return rows


def export_tables(evaluation_path: Path, bootstrap_path: Path, error_path: Path,
                  output_dir: Path) -> dict[str, Any]:
    sources = {
        "evaluation": evaluation_path,
        "bootstrap": bootstrap_path,
        "error_structure": error_path,
    }
    artifacts = {name: load_object(path) for name, path in sources.items()}
    outputs = {
        "selection": output_dir / "evalmuse_test_2600_selection_results.csv",
        "sensitivity": output_dir / "evalmuse_test_2600_threshold_sensitivity.csv",
        "bootstrap": output_dir / "evalmuse_test_2600_bootstrap_contrasts.csv",
        "generator_slices": output_dir / "evalmuse_test_2600_generator_error_structure.csv",
    }
    write_csv(outputs["selection"], selection_rows(artifacts["evaluation"]))
    write_csv(outputs["sensitivity"], sensitivity_rows(artifacts["evaluation"]))
    write_csv(outputs["bootstrap"], bootstrap_rows(artifacts["bootstrap"]))
    write_csv(outputs["generator_slices"], generator_rows(artifacts["error_structure"]))
    return {
        "schema_version": 1,
        "purpose": "aggregate_formal_test_table_export",
        "contains_row_level_labels": False,
        "primary_configuration": PRIMARY_CONFIGURATION,
        "sources": {name: {"path": path.name, "sha256": sha256(path)} for name, path in sources.items()},
        "outputs": {name: {"path": path.name, "sha256": sha256(path)} for name, path in outputs.items()},
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    root = Path(__file__).resolve().parents[1] / "research" / "artifacts"
    parser.add_argument("--evaluation", type=Path, default=root / "evalmuse_test_2600_frozen_selection_evaluation.json")
    parser.add_argument("--bootstrap", type=Path, default=root / "evalmuse_test_2600_frozen_comparison_bootstrap.json")
    parser.add_argument("--error-structure", type=Path, default=root / "evalmuse_test_2600_error_structure.json")
    parser.add_argument("--output-dir", type=Path, default=root)
    parser.add_argument("--receipt", type=Path, default=root / "evalmuse_test_2600_table_export_receipt.json")
    args = parser.parse_args()
    receipt = export_tables(args.evaluation, args.bootstrap, args.error_structure, args.output_dir)
    args.receipt.write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
