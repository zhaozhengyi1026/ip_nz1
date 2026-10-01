"""Apply a development-fitted exploratory mapping without reading labels."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from calibrate_automatic_features import predict
from atomic_availability import unavailable_reasons
from exploratory_channel_identity import verify_binding


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--calibration", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    artifact = json.loads(args.artifact.read_text(encoding="utf-8"))
    receipt = json.loads(args.calibration.read_text(encoding="utf-8"))
    verify_binding(receipt, artifact)
    if receipt.get("analysis_status") != "exploratory_post_reveal_development_only" or receipt.get("test_labels_read") is not False:
        raise ValueError("not a development-only exploratory calibration")
    if artifact["failures"]:
        raise ValueError("runtime failures require review")
    result_rows = []
    for row in artifact["results"]:
        atomic = "questions" in row
        unavailable = bool(unavailable_reasons(row)) if atomic else False
        raw = row.get("atomic_mean_raw") if atomic else row["normalized_yes_probability"]
        if not unavailable and (raw is None or not math.isfinite(raw) or not 0 <= raw <= 1):
            raise ValueError("invalid available score")
        result_rows.append({"sample_id": row["sample_id"],
                            "raw_score": "" if unavailable else raw,
                            "calibrated_score": "" if unavailable else predict(receipt["model"], raw),
                            "available": not unavailable})
    if len({row["sample_id"] for row in result_rows}) != len(result_rows):
        raise ValueError("duplicate sample IDs")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=("sample_id", "raw_score", "calibrated_score", "available"))
        writer.writeheader()
        writer.writerows(result_rows)
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    print(json.dumps({"human_labels_read": False, "rows": len(result_rows),
                      "artifact_sha256": digest(args.artifact),
                      "calibration_sha256": digest(args.calibration),
                      "output_sha256": digest(args.output)}))


if __name__ == "__main__":
    main()
