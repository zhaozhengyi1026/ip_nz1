"""Validate an exploratory scoring output against its source manifest."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--revision", required=True)
    args = parser.parse_args()
    artifact = json.loads(args.artifact.read_text(encoding="utf-8"))
    with args.manifest.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    manifest_bytes = args.manifest.read_bytes()
    allowed = {hashlib.sha256(data).hexdigest() for data in
               (manifest_bytes, manifest_bytes.replace(b"\r\n", b"\n"))}
    if artifact.get("manifest_sha256") not in allowed:
        raise ValueError("manifest hash mismatch")
    if artifact.get("model_id") != args.model or artifact.get("revision") != args.revision:
        raise ValueError("model/revision mismatch")
    if artifact.get("failures"):
        raise ValueError("runtime failures require review")
    results = artifact["results"]
    if [r["sample_id"] for r in results] != [r["sample_id"] for r in rows]:
        raise ValueError("sample sequence/count mismatch")
    if len({r["sample_id"] for r in rows}) != len(rows):
        raise ValueError("duplicate manifest IDs")
    for source, result in zip(rows, results):
        for field in ("prompt_group", "generator", "img_path"):
            if source.get(field, "").replace("\\", "/") != result.get(field, "").replace("\\", "/"):
                raise ValueError(f"identity mismatch: {field}")
        scores = result.get("questions", [result])
        for score in scores:
            for field in ("normalized_yes_probability", "yes_no_total_probability_mass"):
                value = score[field]
                if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                    raise ValueError(f"invalid probability: {field}")
    print(json.dumps({"valid": True, "rows": len(results),
                      "artifact_sha256": hashlib.sha256(args.artifact.read_bytes()).hexdigest(),
                      "human_labels_read_by_validator": False}))


if __name__ == "__main__":
    main()
