#!/usr/bin/env python3
"""Create publication-ready figures from aggregate formal-test CSV tables."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


COLORS = {
    "disagreement": "#677784", "complexity": "#b17a34", "atomic_only": "#6d5b91",
    "discrepancy": "#007f86", "combined": "#172733", "random_100_seed_mean": "#aeb8bd",
}
LABELS = {
    "disagreement": "Disagreement", "complexity": "Complexity", "atomic_only": "Atomic only",
    "discrepancy": "Discrepancy", "combined": "Combined", "random_100_seed_mean": "Random mean",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    if not rows:
        raise ValueError(f"empty aggregate table: {path}")
    return rows


def style() -> None:
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 11,
        "axes.labelsize": 9, "axes.spines.top": False, "axes.spines.right": False,
        "axes.edgecolor": "#60727e", "axes.labelcolor": "#172733",
        "xtick.color": "#374b58", "ytick.color": "#374b58", "figure.facecolor": "white",
    })


def budget_figure(rows: list[dict[str, str]], output: Path) -> None:
    style(); fig, axes = plt.subplots(2, 2, figsize=(9.4, 6.4), sharex=True)
    pools = [("all", "All generators"), ("heldout_generator", "Held-out Dreamina")]
    metrics = [("error_recall", "Error recall"), ("captured_error_mass_fraction", "Captured error mass")]
    for col, (pool, pool_label) in enumerate(pools):
        subset = [r for r in rows if r["pool"] == pool]
        for row_index, (metric, metric_label) in enumerate(metrics):
            ax = axes[row_index, col]
            for method in COLORS:
                selected = sorted((r for r in subset if r["method"] == method), key=lambda r: float(r["budget_fraction"]))
                ax.plot([100*float(r["budget_fraction"]) for r in selected], [float(r[metric]) for r in selected],
                        color=COLORS[method], marker="o", markersize=4, linewidth=2 if method in {"discrepancy","combined"} else 1.25,
                        linestyle="--" if method == "random_100_seed_mean" else "-", label=LABELS[method])
            ax.grid(axis="y", color="#dbe3e7", linewidth=.7); ax.set_ylabel(metric_label)
            ax.set_ylim(bottom=0); ax.set_xticks([5,10,20]); ax.set_title(pool_label if row_index == 0 else "")
            if row_index == 1: ax.set_xlabel("Human review budget (%)")
    handles, labels = axes[0,0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=6, frameon=False, bbox_to_anchor=(.5,-.005))
    fig.suptitle("Frozen audit signals across review budgets", x=.07, ha="left", fontsize=15, fontweight="bold", color="#172733")
    fig.text(.07,.925,"Primary error threshold |automatic − human| > 0.25; random is the 100-seed mean", color="#60727e", fontsize=8.5)
    fig.tight_layout(rect=(0,.07,1,.91)); output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=240, bbox_inches="tight", metadata={"Software":"ip_nz1 aggregate plotter"}); plt.close(fig)


def generator_figure(rows: list[dict[str, str]], output: Path) -> None:
    style(); subset=[r for r in rows if r["pool"]=="all"]
    subset.sort(key=lambda r: float(r["fraction_of_all_error_events_in_agreement_region"]))
    names=[r["generator"].replace("_"," ") for r in subset]
    values=[100*float(r["fraction_of_all_error_events_in_agreement_region"]) for r in subset]
    colors=["#b66c16" if r["generator"]=="Dreamina_v2.0Pro" else "#007f86" for r in subset]
    fig,ax=plt.subplots(figsize=(8.4,6.8)); bars=ax.barh(names,values,color=colors,height=.68)
    ax.axvline(50,color="#8899a3",linewidth=.8,linestyle="--"); ax.set_xlim(0,100)
    ax.set_xlabel("Significant errors inside holistic-agreement region (%)")
    ax.grid(axis="x",color="#dbe3e7",linewidth=.7); ax.set_axisbelow(True)
    ax.bar_label(bars,labels=[f"{v:.1f}" for v in values],padding=3,fontsize=7.5,color="#374b58")
    ax.set_title("Most evaluator errors occur where holistic judges agree",loc="left",fontsize=15,fontweight="bold",color="#172733",pad=24)
    ax.text(0,1.015,"Agreement threshold ≤ 0.10; significant absolute error > 0.25 · orange = held-out generator",transform=ax.transAxes,color="#60727e",fontsize=8.5)
    fig.tight_layout(); output.parent.mkdir(parents=True,exist_ok=True)
    fig.savefig(output,dpi=240,bbox_inches="tight",metadata={"Software":"ip_nz1 aggregate plotter"}); plt.close(fig)


def main() -> None:
    parser=argparse.ArgumentParser(description=__doc__)
    root=Path(__file__).resolve().parents[1]/"research"/"artifacts"
    parser.add_argument("--selection",type=Path,default=root/"evalmuse_test_2600_selection_results.csv")
    parser.add_argument("--generators",type=Path,default=root/"evalmuse_test_2600_generator_error_structure.csv")
    parser.add_argument("--output-dir",type=Path,default=Path(__file__).resolve().parents[1]/"research"/"figures")
    parser.add_argument("--receipt",type=Path,default=root/"evalmuse_test_2600_figure_receipt.json")
    args=parser.parse_args(); budget=args.output_dir/"formal_budget_curves.png"; generators=args.output_dir/"agreement_errors_by_generator.png"
    budget_figure(read_rows(args.selection),budget); generator_figure(read_rows(args.generators),generators)
    receipt={"schema_version":1,"contains_row_level_labels":False,
             "sources":{"selection_sha256":sha256(args.selection),"generator_sha256":sha256(args.generators)},
             "outputs":{"formal_budget_curves.png":sha256(budget),"agreement_errors_by_generator.png":sha256(generators)}}
    args.receipt.write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8"); print(json.dumps(receipt,indent=2))


if __name__=="__main__": main()
