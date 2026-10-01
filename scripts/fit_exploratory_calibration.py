"""Fit fixed isotonic calibration from replacement-development labels only."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from calibrate_automatic_features import fit_isotonic
from atomic_availability import unavailable_reasons
from exploratory_channel_identity import identity


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1] / "research" / "artifacts"
    manifest = root / "evalmuse_replacement_development_400_manifest.csv"
    labels_path = root / "evalmuse_replacement_development_400_hidden_labels.csv"
    def read(path):
        with path.open(encoding="utf-8-sig", newline="") as handle:
            return list(csv.DictReader(handle))
    rows, labels = read(manifest), read(labels_path)
    artifact = json.loads(args.artifact.read_text(encoding="utf-8"))
    ids = [r["sample_id"] for r in rows]
    if len(ids) != 400 or len(set(ids)) != 400:
        raise ValueError("invalid fixed development manifest")
    if [r["sample_id"] for r in artifact["results"]] != ids or artifact["failures"]:
        raise ValueError("not a complete successful development output")
    by_id = {r["sample_id"]: float(r["human_score_01"]) for r in labels}
    if len(labels) != 400 or set(by_id) != set(ids):
        raise ValueError("development label identity mismatch")
    xs, ys, unavailable = [], [], 0
    for row in artifact["results"]:
        if "questions" in row and unavailable_reasons(row):
            unavailable += 1
            continue
        x = row.get("atomic_mean_raw") if "questions" in row else row["normalized_yes_probability"]
        y = by_id[row["sample_id"]]
        if not all(isinstance(v, (int, float)) and math.isfinite(v) and 0 <= v <= 1 for v in (x, y)):
            raise ValueError("invalid calibration value")
        xs.append(x)
        ys.append(y)
    if not xs:
        raise ValueError("no available development scores")
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    receipt = {"analysis_status": "exploratory_post_reveal_development_only",
               "channel_identity": identity(artifact),
               "calibration_method": "fixed_isotonic", "fit_rows": len(xs),
               "unavailable_rows": unavailable, "test_labels_read": False,
               "source_artifact_sha256": digest(args.artifact),
               "development_manifest_sha256": digest(manifest),
               "development_labels_sha256": digest(labels_path),
               "model": fit_isotonic(xs, ys)}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=2)
        handle.write("\n")
    print(f"fit {len(xs)} development rows; unavailable={unavailable}")


if __name__ == "__main__":
    main()
