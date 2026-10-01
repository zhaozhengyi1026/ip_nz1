"""Build label-free deterministic canary inputs from frozen production inputs."""

import argparse
import csv
import hashlib
import json
from pathlib import Path

from run_atomic_smoke import load_question_artifact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--count", type=int, default=10)
    args = parser.parse_args()
    if args.count < 1:
        raise ValueError("count must be positive")
    with args.manifest.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        fields = reader.fieldnames
        rows = list(reader)
    if not fields or not {"sample_id", "prompt_group", "img_path"}.issubset(fields):
        raise ValueError("missing manifest identity fields")
    if any("label" in field.lower() or "score" in field.lower() for field in fields):
        raise ValueError("manifest must be label-free")
    if len({row["sample_id"] for row in rows}) != len(rows):
        raise ValueError("duplicate sample IDs")
    records, failures = load_question_artifact(args.questions)
    if {row["prompt_group"] for row in rows} != set(records) | set(failures):
        raise ValueError("source manifest/question group mismatch")
    if len(rows) < args.count:
        raise ValueError("manifest smaller than requested count")
    selected = sorted(rows, key=lambda row: hashlib.sha256(
        ("exploratory-canary-v1:" + row["sample_id"]).encode()).hexdigest())[:args.count]
    groups = {row["prompt_group"] for row in selected}
    artifact = json.loads(args.questions.read_text(encoding="utf-8"))
    artifact["records"] = [item for item in artifact["records"] if item["prompt_group"] in groups]
    artifact["failures"] = [item for item in artifact["failures"] if item["prompt_group"] in groups]
    artifact["subset_provenance"] = {
        "source_questions_sha256": hashlib.sha256(args.questions.read_bytes()).hexdigest(),
        "source_manifest_sha256": hashlib.sha256(args.manifest.read_bytes()).hexdigest(),
        "selected_prompt_groups": sorted(groups),
        "note": "Records/failures are a subset; inherited generation runtime and source-job metadata describe the original full artifact, not this subset.",
    }
    args.output_dir.mkdir(parents=True, exist_ok=True)
    outputs = [args.output_dir / name for name in ("manifest.csv", "questions.json", "receipt.json")]
    if any(path.exists() for path in outputs):
        raise FileExistsError("canary outputs already exist; choose a new directory")
    with outputs[0].open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(selected)
    outputs[1].write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    digest = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
    receipt = {"analysis_status": "exploratory_post_reveal_canary",
               "human_labels_read": False, "rows": len(selected),
               "successful_question_groups": len(groups & set(records)),
               "failed_question_groups": len(groups & set(failures)),
               "selection_rule": "sha256(exploratory-canary-v1:sample_id), ascending",
               "source_manifest_sha256": digest(args.manifest),
               "source_questions_sha256": digest(args.questions),
               "manifest_sha256": digest(outputs[0]), "questions_sha256": digest(outputs[1]),
               "implementation_sha256": digest(Path(__file__))}
    outputs[2].write_text(json.dumps(receipt, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(receipt))


if __name__ == "__main__":
    main()
