#!/usr/bin/env python3
"""Run deterministic next-token Yes/No scoring on a small image manifest."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import math
import platform
import time
from pathlib import Path, PurePosixPath
from typing import Any
try:
    from .exploratory_prompt_templates import HOLISTIC_VERIFICATION
except ImportError:
    from exploratory_prompt_templates import HOLISTIC_VERIFICATION

import torch
import transformers
from PIL import Image
from transformers import (
    AutoProcessor,
    Gemma3ForConditionalGeneration,
    Qwen3VLForConditionalGeneration,
)


DEFAULT_MODEL = "Qwen/Qwen3-VL-8B-Instruct"
DEFAULT_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
YES_VARIANTS = ("Yes", " yes", "YES")
NO_VARIANTS = ("No", " no", "NO")
QUESTION = (
    "Does this image faithfully satisfy the factual content and requested "
    "attributes in the prompt below? Ignore purely aesthetic preference unless "
    "the prompt explicitly requests a style. Answer Yes or No. Prompt: {prompt}"
)
ORIGINAL_QUESTION = QUESTION
ALTERNATIVE_QUESTION = (
    "Does this image satisfy the complete description below, including the "
    "described objects, their counts, attributes, actions, and relationships? "
    "Include requested text and style when present. Description: {prompt}\n"
    "Answer with exactly one word: Yes or No. Do not provide an explanation, "
    "introduction, or formatting. Your first word must be Yes or No."
)


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--image-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--max-new-tokens", type=int, default=8)
    parser.add_argument("--repeat-first", action="store_true")
    parser.add_argument("--batch-check-size", type=int, default=0)
    parser.add_argument("--question-template", choices=("original", "alternative", "verification"), default="original")
    return parser.parse_args()


def load_manifest(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    required = {"sample_id", "prompt", "img_path"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"manifest must contain non-empty columns: {sorted(required)}")
    return rows


def safe_image_path(root: Path, relative: str) -> Path:
    path = PurePosixPath(relative.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"unsafe image path: {relative}")
    result = root.joinpath(*path.parts)
    if not result.is_file():
        raise FileNotFoundError(result)
    return result


def token_variant_map(tokenizer: Any) -> dict[str, dict[str, Any]]:
    result: dict[str, dict[str, Any]] = {}
    for text in YES_VARIANTS + NO_VARIANTS:
        token_ids = tokenizer.encode(text, add_special_tokens=False)
        result[text] = {
            "token_ids": token_ids,
            "tokens": tokenizer.convert_ids_to_tokens(token_ids),
            "single_token": len(token_ids) == 1,
        }
    invalid = [text for text, item in result.items() if not item["single_token"]]
    if invalid:
        raise RuntimeError(f"non-single-token answer variants: {invalid}")
    return result


def unique_ids(variant_map: dict[str, dict[str, Any]], variants: tuple[str, ...]) -> list[int]:
    return sorted({variant_map[text]["token_ids"][0] for text in variants})


def score_one(
    model: Any,
    processor: AutoProcessor,
    row: dict[str, str],
    image_path: Path,
    yes_ids: list[int],
    no_ids: list[int],
    max_new_tokens: int,
) -> dict[str, Any]:
    with Image.open(image_path) as opened:
        image = opened.convert("RGB")
        image_size = list(image.size)
        messages = [
            {
                "role": "user",
                "content": [
                    {"type": "image", "image": image},
                    {"type": "text", "text": QUESTION.format(prompt=row["prompt"])},
                ],
            }
        ]
        inputs = processor.apply_chat_template(
            messages,
            tokenize=True,
            add_generation_prompt=True,
            return_dict=True,
            return_tensors="pt",
        )
    inputs = inputs.to(model.device)
    torch.cuda.synchronize()
    started = time.perf_counter()
    with torch.inference_mode():
        generated = model.generate(
            **inputs,
            max_new_tokens=max_new_tokens,
            do_sample=False,
            return_dict_in_generate=True,
            output_scores=True,
            use_cache=True,
        )
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - started
    logits = generated.scores[0][0].float()
    log_probs = torch.log_softmax(logits, dim=-1)
    yes_log_mass = torch.logsumexp(log_probs[yes_ids], dim=0)
    no_log_mass = torch.logsumexp(log_probs[no_ids], dim=0)
    normalized_yes = torch.softmax(torch.stack((yes_log_mass, no_log_mass)), dim=0)[0]
    total_mass = torch.exp(torch.logsumexp(torch.stack((yes_log_mass, no_log_mass)), dim=0))
    top_values, top_ids = torch.topk(log_probs, k=10)
    input_length = inputs["input_ids"].shape[-1]
    generated_ids = generated.sequences[0, input_length:]
    return {
        "sample_id": row["sample_id"],
        "img_path": row["img_path"].replace("\\", "/"),
        "prompt_group": row.get("prompt_group", ""),
        "generator": row.get("generator", ""),
        "image_size": image_size,
        "input_token_count": int(input_length),
        "generated_token_ids": generated_ids.tolist(),
        "generated_text": processor.tokenizer.decode(generated_ids, skip_special_tokens=True),
        "yes_log_mass": float(yes_log_mass.item()),
        "no_log_mass": float(no_log_mass.item()),
        "yes_no_total_probability_mass": float(total_mass.item()),
        "normalized_yes_probability": float(normalized_yes.item()),
        "top_next_tokens": [
            {
                "token_id": int(token_id),
                "token": processor.tokenizer.decode([int(token_id)]),
                "probability": math.exp(float(log_probability)),
            }
            for token_id, log_probability in zip(top_ids.tolist(), top_values.tolist())
        ],
        "inference_seconds": elapsed,
    }


def score_batch(
    model: Any,
    processor: AutoProcessor,
    rows: list[dict[str, str]],
    image_root: Path,
    yes_ids: list[int],
    no_ids: list[int],
) -> dict[str, Any]:
    conversations: list[list[dict[str, Any]]] = []
    for row in rows:
        image_path = safe_image_path(image_root, row["img_path"])
        with Image.open(image_path) as opened:
            image = opened.convert("RGB")
        conversations.append(
            [
                {
                    "role": "user",
                    "content": [
                        {"type": "image", "image": image},
                        {"type": "text", "text": QUESTION.format(prompt=row["prompt"])},
                    ],
                }
            ]
        )
    inputs = processor.apply_chat_template(
        conversations,
        tokenize=True,
        add_generation_prompt=True,
        padding=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)
    torch.cuda.synchronize()
    started = time.perf_counter()
    with torch.inference_mode():
        generated = model.generate(
            **inputs,
            max_new_tokens=1,
            do_sample=False,
            return_dict_in_generate=True,
            output_scores=True,
            use_cache=True,
        )
    torch.cuda.synchronize()
    logits = generated.scores[0].float()
    log_probs = torch.log_softmax(logits, dim=-1)
    yes_log_mass = torch.logsumexp(log_probs[:, yes_ids], dim=1)
    no_log_mass = torch.logsumexp(log_probs[:, no_ids], dim=1)
    scores = torch.softmax(torch.stack((yes_log_mass, no_log_mass), dim=1), dim=1)[:, 0]
    return {
        "batch_size": len(rows),
        "padded_input_token_count": int(inputs["input_ids"].shape[-1]),
        "elapsed_seconds": time.perf_counter() - started,
        "scores": [
            {"sample_id": row["sample_id"], "normalized_yes_probability": float(score)}
            for row, score in zip(rows, scores.tolist())
        ],
    }


def load_model(model_id: str, revision: str) -> Any:
    common = {
        "revision": revision,
        "dtype": torch.bfloat16,
        "device_map": "cuda:0",
    }
    if model_id.startswith("Qwen/Qwen3-VL-"):
        return Qwen3VLForConditionalGeneration.from_pretrained(model_id, **common).eval()
    if model_id.startswith("google/gemma-3-"):
        return Gemma3ForConditionalGeneration.from_pretrained(model_id, **common).eval()
    raise ValueError(f"unsupported model family: {model_id}")


def main() -> None:
    global QUESTION
    args = parse_args()
    QUESTION = {"original": ORIGINAL_QUESTION, "alternative": ALTERNATIVE_QUESTION,
                "verification": HOLISTIC_VERIFICATION}[args.question_template]
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required for this smoke test")
    torch.manual_seed(0)
    torch.cuda.manual_seed_all(0)
    rows = load_manifest(args.manifest)

    load_started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(args.model, revision=args.revision)
    processor.tokenizer.padding_side = "left"
    model = load_model(args.model, args.revision)
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - load_started
    load_peak_bytes = torch.cuda.max_memory_allocated()
    torch.cuda.reset_peak_memory_stats()

    variants = token_variant_map(processor.tokenizer)
    yes_ids = unique_ids(variants, YES_VARIANTS)
    no_ids = unique_ids(variants, NO_VARIANTS)
    if set(yes_ids) & set(no_ids):
        raise RuntimeError("Yes and No variant token sets overlap")

    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for row_index, row in enumerate(rows):
        image_path = safe_image_path(args.image_root, row["img_path"])
        attempts = 0
        while attempts < 2:
            attempts += 1
            try:
                result = score_one(
                    model, processor, row, image_path, yes_ids, no_ids, args.max_new_tokens
                )
                result["attempts"] = attempts
                results.append(result)
                print(
                    f"{row_index + 1}/{len(rows)} {row['sample_id']} "
                    f"score={result['normalized_yes_probability']:.6f} "
                    f"mass={result['yes_no_total_probability_mass']:.6f} "
                    f"seconds={result['inference_seconds']:.3f}",
                    flush=True,
                )
                break
            except Exception as error:  # preserve an explicit retry/failure trail
                failures.append(
                    {"sample_id": row["sample_id"], "attempt": attempts, "error": repr(error)}
                )
                if attempts == 2:
                    print(f"FAILED {row['sample_id']}: {error!r}", flush=True)

    repeat_check: dict[str, Any] | None = None
    if args.repeat_first and results:
        row = rows[0]
        repeated = score_one(
            model,
            processor,
            row,
            safe_image_path(args.image_root, row["img_path"]),
            yes_ids,
            no_ids,
            args.max_new_tokens,
        )
        repeat_check = {
            "sample_id": row["sample_id"],
            "first_score": results[0]["normalized_yes_probability"],
            "repeat_score": repeated["normalized_yes_probability"],
            "absolute_difference": abs(
                results[0]["normalized_yes_probability"]
                - repeated["normalized_yes_probability"]
            ),
            "same_generated_token_ids": (
                results[0]["generated_token_ids"] == repeated["generated_token_ids"]
            ),
        }

    batch_check: dict[str, Any] | None = None
    if args.batch_check_size:
        if args.batch_check_size < 2 or args.batch_check_size > len(rows):
            raise ValueError("--batch-check-size must be between 2 and the manifest size")
        batch_check = score_batch(
            model,
            processor,
            rows[: args.batch_check_size],
            args.image_root,
            yes_ids,
            no_ids,
        )
        single_scores = {item["sample_id"]: item["normalized_yes_probability"] for item in results}
        for item in batch_check["scores"]:
            item["single_score"] = single_scores[item["sample_id"]]
            item["absolute_difference"] = abs(
                item["normalized_yes_probability"] - item["single_score"]
            )
        batch_check["maximum_absolute_difference"] = max(
            item["absolute_difference"] for item in batch_check["scores"]
        )

    artifact = {
        "schema_version": 1,
        "model_id": args.model,
        "revision": args.revision,
        "dtype": "bfloat16",
        "device": torch.cuda.get_device_name(0),
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "question_template": QUESTION,
        "question_template_name": args.question_template,
        "question_template_sha256": hashlib.sha256(QUESTION.encode("utf-8")).hexdigest(),
        "manifest_sha256": file_sha256(args.manifest),
        "answer_token_variants": variants,
        "yes_token_ids_deduplicated": yes_ids,
        "no_token_ids_deduplicated": no_ids,
        "load_seconds": load_seconds,
        "load_peak_memory_bytes": load_peak_bytes,
        "inference_peak_memory_bytes": torch.cuda.max_memory_allocated(),
        "max_new_tokens": args.max_new_tokens,
        "determinism_repeat": repeat_check,
        "batch_consistency": batch_check,
        "results": results,
        "failures": failures,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}: results={len(results)}, failures={len(failures)}", flush=True)
    if len(results) != len(rows):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
