#!/usr/bin/env python3
"""Record exact model revisions and inspect Yes/No tokenizer variants."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from huggingface_hub import HfApi, model_info
from transformers import AutoTokenizer


MODELS = (
    "Qwen/Qwen3-VL-8B-Instruct",
    "google/gemma-3-12b-it",
    "Qwen/Qwen2-VL-7B-Instruct",
)
VARIANTS = ("Yes", " yes", "No", " no", "YES", "NO")


def inspect_model(model_id: str) -> dict[str, object]:
    info = model_info(model_id)
    tokenizer = AutoTokenizer.from_pretrained(model_id, revision=info.sha)
    variants = {}
    for text in VARIANTS:
        ids = tokenizer.encode(text, add_special_tokens=False)
        variants[text] = {
            "token_ids": ids,
            "tokens": tokenizer.convert_ids_to_tokens(ids),
            "single_token": len(ids) == 1,
        }
    return {
        "model_id": model_id,
        "revision": info.sha,
        "private": info.private,
        "gated": getattr(info, "gated", None),
        "library_name": info.library_name,
        "pipeline_tag": info.pipeline_tag,
        "tokenizer_variants": variants,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--models", nargs="*", default=list(MODELS))
    args = parser.parse_args()
    HfApi().whoami()
    results = {"models": []}
    for model_id in args.models:
        try:
            results["models"].append(inspect_model(model_id))
        except Exception as error:
            results["models"].append({"model_id": model_id, "error": repr(error)})
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(results, indent=2), encoding="utf-8")
    if any("error" in model for model in results["models"]):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
