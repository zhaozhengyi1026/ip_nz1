#!/usr/bin/env python3
"""Plot aggregate-only results from the exploratory failure review."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt


ORDER = [
    "common_error_missed_by_disagreement",
    "disagreement_true_positive",
    "discrepancy_unique_true_positive",
    "discrepancy_false_positive",
]
LABELS = ["Common error\nmissed by disagreement", "Disagreement\ntrue positive", "Discrepancy-only\ntrue positive", "Discrepancy\nfalse positive"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    data = json.loads(args.summary.read_text(encoding="utf-8"))
    if data.get("contains_row_level_data") is not False or data.get("reviewer_count") != 1:
        raise ValueError("expected a one-reviewer aggregate-only summary")
    reviewer = data["per_reviewer"][0]
    categories = reviewer["category_by_stratum"]
    references = reviewer["reference_score_questionable_by_stratum"]
    totals = [sum(categories[name].values()) for name in ORDER]
    visible = [1 - categories[name].get("no_clear_failure", 0) / total for name, total in zip(ORDER, totals)]
    questionable = [references[name].get("yes", 0) / total for name, total in zip(ORDER, totals)]

    plt.rcParams.update({"font.size": 10, "axes.titlesize": 12, "axes.labelsize": 10})
    fig, ax = plt.subplots(figsize=(8.6, 5.2))
    fig.subplots_adjust(left=0.10, right=0.98, top=0.88, bottom=0.25)
    x = range(len(ORDER)); width = 0.36
    bars_a = ax.bar([v - width / 2 for v in x], visible, width, label="Visible failure", color="#007f86")
    bars_b = ax.bar([v + width / 2 for v in x], questionable, width, label="Reference judged unreasonable", color="#b66c16")
    ax.set_ylim(0, 1)
    ax.set_ylabel("Share of reviewed cases")
    ax.set_xticks(list(x), LABELS)
    ax.set_title("Exploratory 64-case review by frozen diagnostic stratum")
    ax.grid(axis="y", color="#d8e0e3", linewidth=0.8)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, ncol=2, loc="upper center")
    for bars in (bars_a, bars_b):
        ax.bar_label(bars, labels=[f"{bar.get_height():.0%}" for bar in bars], padding=3, fontsize=9)
    fig.text(0.10, 0.04, "Post-reveal exploratory analysis; one reviewer; deliberately stratified sample.", color="#60727e", fontsize=8)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(args.output, dpi=180, metadata={"Software": "ip_nz1 deterministic plotting script"})
    plt.close(fig)


if __name__ == "__main__":
    main()
