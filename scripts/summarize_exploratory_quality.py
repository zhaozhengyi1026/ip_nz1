"""Summarize scoring availability and measured time without human labels."""
import argparse
from collections import Counter
import json
import re
from pathlib import Path
from atomic_availability import unavailable_reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("artifact", type=Path)
    args = parser.parse_args()
    artifact = json.loads(args.artifact.read_text(encoding="utf-8"))
    rows = artifact["results"]
    atomic = any("questions" in row for row in rows)
    scores = [q for row in rows for q in row["questions"]] if atomic else rows
    reasons = Counter(reason for row in rows for reason in unavailable_reasons(row)) if atomic else Counter()
    # The legacy row counter also marks question-generation unavailability.
    # True execution failures are counted separately from artifact['failures'].
    if "runtime_failure" in reasons:
        reasons["atomic_failure_marker_including_generation"] = reasons.pop("runtime_failure")
    report = {"human_labels_read": False, "rows": len(rows),
              "runtime_failure_records": len(artifact["failures"]),
              "visual_calls": len(scores), "input_tokens": sum(q["input_token_count"] for q in scores),
              "measured_inference_seconds": sum(q["inference_seconds"] for q in scores),
              "load_seconds": artifact["load_seconds"],
              "minimum_answer_mass": min(q["yes_no_total_probability_mass"] for q in scores),
              "nonbinary_first_word_answers": sum(not bool(re.match(
                  r"^(yes|no)\b", q["generated_text"].strip(), re.I)) for q in scores),
              "answers_below_mass_0_5": sum(q["yes_no_total_probability_mass"] < 0.5 for q in scores),
              "unavailable_reason_counts": dict(reasons),
              "availability_threshold_sensitivity": {
                  str(threshold): sum(bool(unavailable_reasons(row, threshold)) for row in rows)
                  for threshold in (0.1, 0.5, 0.9)} if atomic else None}
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
