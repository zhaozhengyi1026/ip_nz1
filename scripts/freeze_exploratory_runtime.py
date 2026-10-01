"""Record immutable input and runtime hashes before exploratory production."""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    files = ["research/exploratory_compute_robustness_protocol_v1.md",
             "research/exploratory_compute_robustness_protocol_v2.md",
             "scripts/run_holistic_smoke.py", "scripts/run_atomic_smoke.py",
             "scripts/atomic_availability.py", "scripts/freeze_exploratory_runtime.py",
             "superpod/exploratory_production_job.sbatch"]
    for name in ("evalmuse_replacement_development_400_manifest.csv",
                 "evalmuse_test_2600_manifest.csv",
                 "qwen3vl-atomic-claim-questions-replacement-final.json",
                 "qwen3vl-atomic-claim-questions-test-final.json"):
        files.append("research/artifacts/" + name)
    receipt = {"status": "exploratory_post_reveal_runtime_freeze",
               "created_utc": datetime.now(timezone.utc).isoformat(),
               "human_labels_read": False,
               "canary_job": "627771",
               "sha256": {name: hashlib.sha256((root / name).read_bytes()).hexdigest()
                          for name in files},
               "model_revisions": {"Qwen/Qwen3-VL-8B-Instruct": "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b",
                                   "google/gemma-3-12b-it": "96b6f1eccf38110c56df3a15bffe176da04bfd80"}}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(receipt, handle, indent=2)
        handle.write("\n")
    print(f"frozen {len(files)} source files: {args.output}")


if __name__ == "__main__":
    main()
