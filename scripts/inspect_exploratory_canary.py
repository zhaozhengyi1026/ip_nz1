"""Report canary diagnostics without reading human labels."""
import argparse
import json
from pathlib import Path
from atomic_availability import unavailable_reasons


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    for path in sorted(args.directory.glob("*/*holistic.json")):
        artifact = json.loads(path.read_text(encoding="utf-8"))
        for row in artifact["results"]:
            if row["yes_no_total_probability_mass"] < 0.5:
                print(json.dumps({"file": str(path), "low_mass_answer": row["generated_text"],
                    "answer_mass": row["yes_no_total_probability_mass"],
                    "top_tokens": row["top_next_tokens"][:3]}))
        print(json.dumps({"file": str(path), "rows": len(artifact["results"]),
            "failures": len(artifact["failures"]),
            "repeat_difference": artifact["determinism_repeat"]["absolute_difference"],
            "batch_difference": artifact["batch_consistency"]["maximum_absolute_difference"],
            "minimum_answer_mass": min(row["yes_no_total_probability_mass"] for row in artifact["results"])}))
    for path in sorted(args.directory.glob("*/gemma-atomic.json")):
        artifact = json.loads(path.read_text(encoding="utf-8"))
        questions = [q for row in artifact["results"] for q in row["questions"]]
        print(json.dumps({"file": str(path), "rows": len(artifact["results"]),
            "failures": len(artifact["failures"]), "questions": len(questions),
            "unavailable_samples": sum(bool(unavailable_reasons(row)) for row in artifact["results"]),
            "minimum_answer_mass": min(q["yes_no_total_probability_mass"] for q in questions),
            "generated_answers": sorted({q["generated_text"] for q in questions})}))


if __name__ == "__main__":
    main()
