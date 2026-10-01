"""Verify production runtime freeze against the current local source files."""
import argparse
import hashlib
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    artifact = json.loads(args.receipt.read_text(encoding="utf-8"))
    if artifact.get("status") != "exploratory_post_reveal_runtime_freeze" or artifact.get("human_labels_read") is not False:
        raise ValueError("not a label-free exploratory runtime freeze")
    root = Path(__file__).resolve().parents[1]
    expected = {"scripts/run_holistic_smoke.py", "scripts/run_atomic_smoke.py",
                "scripts/atomic_availability.py", "scripts/freeze_exploratory_runtime.py",
                "superpod/exploratory_production_job.sbatch",
                "research/exploratory_compute_robustness_protocol_v1.md",
                "research/exploratory_compute_robustness_protocol_v2.md"}
    expected.update("research/artifacts/" + name for name in (
        "evalmuse_replacement_development_400_manifest.csv", "evalmuse_test_2600_manifest.csv",
        "qwen3vl-atomic-claim-questions-replacement-final.json",
        "qwen3vl-atomic-claim-questions-test-final.json"))
    if set(artifact["sha256"]) != expected:
        raise ValueError("incomplete or unexpected frozen file set")
    mismatches = [name for name, digest in artifact["sha256"].items()
                  if hashlib.sha256((root / name).read_bytes()).hexdigest() != digest]
    if mismatches:
        raise ValueError(f"runtime source mismatch: {mismatches}")
    print(f"OK: {len(expected)} runtime source hashes match")


if __name__ == "__main__":
    main()
