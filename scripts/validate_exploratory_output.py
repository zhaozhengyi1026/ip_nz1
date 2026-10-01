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
    parser.add_argument("--questions", type=Path)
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
    frozen = None
    if args.questions:
        data = args.questions.read_bytes()
        allowed_question_hashes = {hashlib.sha256(value).hexdigest()
                                   for value in (data, data.replace(b"\r\n", b"\n"))}
        if artifact.get("question_artifact_sha256") not in allowed_question_hashes:
            raise ValueError("frozen question hash mismatch")
        question_artifact = json.loads(data)
        frozen = {record["prompt_group"]: record["questions"]
                  for record in question_artifact["records"]}
        generation_failures = {record["prompt_group"] for record in question_artifact["failures"]}
    if [r["sample_id"] for r in results] != [r["sample_id"] for r in rows]:
        raise ValueError("sample sequence/count mismatch")
    if len({r["sample_id"] for r in rows}) != len(rows):
        raise ValueError("duplicate manifest IDs")
    for source, result in zip(rows, results):
        if frozen is not None:
            group = source["prompt_group"]
            if group not in frozen and group not in generation_failures:
                raise ValueError("missing frozen prompt group")
            expected_questions = frozen.get(group, [])
            actual_questions = result["questions"]
            if len(expected_questions) != len(actual_questions):
                raise ValueError("frozen question coverage mismatch")
            for expected_question, actual_question in zip(expected_questions, actual_questions):
                for field, value in expected_question.items():
                    if actual_question.get(field) != value:
                        raise ValueError(f"frozen question mapping mismatch: {field}")
                score = actual_question["normalized_yes_probability"] if expected_question["answer"] == "Yes" else actual_question["normalized_no_probability"]
                if abs(actual_question["expected_answer_probability"] - score) > 1e-7:
                    raise ValueError("expected-answer probability mismatch")
            if not expected_questions and result.get("atomic_mean_raw") is not None:
                raise ValueError("fabricated atomic aggregate on unavailable questions")
            if expected_questions:
                values = [q["expected_answer_probability"] for q in actual_questions]
                if abs(result["atomic_mean_raw"] - sum(values) / len(values)) > 1e-7:
                    raise ValueError("atomic mean mismatch")
        for field in ("prompt_group", "generator", "img_path"):
            if source.get(field, "").replace("\\", "/") != result.get(field, "").replace("\\", "/"):
                raise ValueError(f"identity mismatch: {field}")
        scores = result.get("questions", [result])
        for score in scores:
            probability_fields = ["normalized_yes_probability", "yes_no_total_probability_mass"]
            if "questions" in result:
                probability_fields += ["normalized_no_probability", "expected_answer_probability"]
            for field in probability_fields:
                value = score[field]
                if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
                    raise ValueError(f"invalid probability: {field}")
        for field in ("atomic_mean_raw", "atomic_min_raw"):
            if result.get(field) is not None:
                value = result[field]
                if not math.isfinite(value) or not 0 <= value <= 1:
                    raise ValueError(f"invalid aggregate: {field}")
    print(json.dumps({"valid": True, "rows": len(results),
                      "artifact_sha256": hashlib.sha256(args.artifact.read_bytes()).hexdigest(),
                      "human_labels_read_by_validator": False}))


if __name__ == "__main__":
    main()
