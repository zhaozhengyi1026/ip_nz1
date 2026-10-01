#!/usr/bin/env python3
"""Score validated atomic questions against images with Qwen3-VL or Gemma 3."""

from __future__ import annotations

import argparse
import binascii
import csv
import hashlib
import json
import platform
import time
from pathlib import Path, PurePosixPath
from typing import Any
try:
    from .exploratory_prompt_templates import ATOMIC_ORIGINAL, ATOMIC_VERIFICATION
except ImportError:
    from exploratory_prompt_templates import ATOMIC_ORIGINAL, ATOMIC_VERIFICATION

DEFAULT_MODEL = "Qwen/Qwen3-VL-8B-Instruct"
DEFAULT_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
YES_VARIANTS = ("Yes", " yes", "YES")
NO_VARIANTS = ("No", " no", "NO")
QUESTION_TEMPLATE = ATOMIC_ORIGINAL


def load_runtime_dependencies() -> None:
    """Import GPU/model dependencies only when inference is actually launched."""
    global torch, transformers, Image, AutoProcessor, Qwen3VLForConditionalGeneration, Gemma3ForConditionalGeneration
    import torch
    import transformers
    from PIL import Image
    from transformers import AutoProcessor, Qwen3VLForConditionalGeneration, Gemma3ForConditionalGeneration


def load_model(model_id: str, revision: str) -> Any:
    if model_id.startswith("Qwen/Qwen3-VL-"):
        model_class = Qwen3VLForConditionalGeneration
    elif model_id.startswith("google/gemma-3-"):
        model_class = Gemma3ForConditionalGeneration
    else:
        raise ValueError(f"unsupported model family: {model_id}")
    return model_class.from_pretrained(
        model_id, revision=revision, dtype=torch.bfloat16, device_map="cuda:0"
    ).eval()


def file_sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--image-root", type=Path, required=True)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--question-audit", type=Path)
    parser.add_argument("--allow-question-generation-failures", action="store_true")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--question-template", choices=("original", "verification"), default="original")
    return parser.parse_args()


def read_rows(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    required = {"sample_id", "prompt_group", "img_path"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"manifest missing required columns: {sorted(required)}")
    return rows


def safe_image_path(root: Path, relative: str) -> Path:
    path = PurePosixPath(relative.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"unsafe image path: {relative}")
    result = root.joinpath(*path.parts)
    if not result.is_file():
        raise FileNotFoundError(result)
    return result


def load_question_artifact(
    path: Path,
) -> tuple[dict[str, dict[str, Any]], dict[str, dict[str, Any]]]:
    """Load legacy smoke or frozen schema-v9 questions without dropping failures."""
    artifact = json.loads(path.read_text(encoding="utf-8"))
    if artifact.get("schema_version") not in {1, 9}:
        raise ValueError("question artifact schema_version must be 1 or 9")
    records = artifact.get("records")
    failures = artifact.get("failures")
    if not isinstance(records, list) or not isinstance(failures, list):
        raise ValueError("question artifact records and failures must be lists")
    all_items = records + failures
    groups = [item.get("prompt_group") for item in all_items]
    if any(not isinstance(group, str) or not group for group in groups):
        raise ValueError("question artifact contains an item without prompt_group")
    if len(set(groups)) != len(groups):
        raise ValueError("duplicate prompt_group across question records/failures")
    result = {record["prompt_group"]: record for record in records}
    failure_result = {failure["prompt_group"]: failure for failure in failures}
    return result, failure_result


def load_audit(path: Path) -> dict[str, dict[str, Any]]:
    artifact = json.loads(path.read_text(encoding="utf-8"))
    if artifact.get("image_or_human_label_used") is not False:
        raise ValueError("question audit must explicitly state that no image or human label was used")
    return artifact["review_status_by_prompt_group"]


def answer_token_ids(tokenizer: Any, variants: tuple[str, ...]) -> list[int]:
    ids: set[int] = set()
    for variant in variants:
        encoded = tokenizer.encode(variant, add_special_tokens=False)
        if len(encoded) != 1:
            raise ValueError(f"answer variant is not one token: {variant!r} -> {encoded}")
        ids.add(encoded[0])
    return sorted(ids)


def score_question(
    model: Qwen3VLForConditionalGeneration,
    processor: AutoProcessor,
    image: Image.Image,
    question: str,
    yes_ids: list[int],
    no_ids: list[int],
) -> dict[str, Any]:
    messages = [
        {
            "role": "user",
            "content": [
                {"type": "image", "image": image},
                {"type": "text", "text": QUESTION_TEMPLATE.format(question=question)},
            ],
        }
    ]
    inputs = processor.apply_chat_template(
        messages,
        tokenize=True,
        add_generation_prompt=True,
        return_dict=True,
        return_tensors="pt",
    ).to(model.device)
    torch.cuda.synchronize()
    started = time.perf_counter()
    with torch.inference_mode():
        generated = model.generate(
            **inputs,
            max_new_tokens=4,
            do_sample=False,
            return_dict_in_generate=True,
            output_scores=True,
            use_cache=True,
        )
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - started
    log_probs = torch.log_softmax(generated.scores[0][0].float(), dim=-1)
    yes_log_mass = torch.logsumexp(log_probs[yes_ids], dim=0)
    no_log_mass = torch.logsumexp(log_probs[no_ids], dim=0)
    normalized = torch.softmax(torch.stack((yes_log_mass, no_log_mass)), dim=0)
    total_mass = torch.exp(torch.logsumexp(torch.stack((yes_log_mass, no_log_mass)), dim=0))
    input_length = inputs["input_ids"].shape[-1]
    generated_ids = generated.sequences[0, input_length:]
    return {
        "normalized_yes_probability": float(normalized[0]),
        "normalized_no_probability": float(normalized[1]),
        "yes_no_total_probability_mass": float(total_mass),
        "generated_text": processor.tokenizer.decode(generated_ids, skip_special_tokens=True),
        "input_token_count": int(input_length),
        "inference_seconds": elapsed,
    }


def main() -> None:
    global QUESTION_TEMPLATE
    load_runtime_dependencies()
    args = parse_args()
    QUESTION_TEMPLATE = ATOMIC_VERIFICATION if args.question_template == "verification" else ATOMIC_ORIGINAL
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required")
    rows = read_rows(args.manifest)
    questions_by_group, question_failures_by_group = load_question_artifact(args.questions)
    manifest_groups = [row["prompt_group"] for row in rows]
    artifact_groups = set(questions_by_group) | set(question_failures_by_group)
    if set(manifest_groups) != artifact_groups:
        missing = sorted(set(manifest_groups) - artifact_groups)
        extra = sorted(artifact_groups - set(manifest_groups))
        raise ValueError(
            f"question artifact/manifest group mismatch: missing={missing}, extra={extra}"
        )
    audit_by_group = load_audit(args.question_audit) if args.question_audit else None
    torch.manual_seed(0)
    torch.cuda.manual_seed_all(0)

    load_started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(args.model, revision=args.revision)
    model = load_model(args.model, args.revision)
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - load_started
    torch.cuda.reset_peak_memory_stats()
    yes_ids = answer_token_ids(processor.tokenizer, YES_VARIANTS)
    no_ids = answer_token_ids(processor.tokenizer, NO_VARIANTS)
    if set(yes_ids) & set(no_ids):
        raise ValueError("Yes and No variant token sets overlap")

    results: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for row_index, row in enumerate(rows):
        group = row["prompt_group"]
        if group not in questions_by_group:
            if not args.allow_question_generation_failures or group not in question_failures_by_group:
                raise KeyError(f"missing question record for prompt_group {group}")
            failure = question_failures_by_group[group]
            results.append(
                {
                    "sample_id": row["sample_id"],
                    "prompt_group": group,
                    "generator": row.get("generator", ""),
                    "img_path": row["img_path"].replace("\\", "/"),
                    "coverage_pass": False,
                    "coverage_notes": f"question generation failed: {failure.get('error', '')}",
                    "atomic_question_count": 0,
                    "atomic_invalid_count": 0,
                    "atomic_failure_count": 1,
                    "atomic_mean_raw": None,
                    "atomic_min_raw": None,
                    "questions": [],
                }
            )
            print(
                f"{row_index + 1}/{len(rows)} {row['sample_id']} "
                "questions=0 generation_failure=1",
                flush=True,
            )
            continue
        if audit_by_group is not None:
            if group not in audit_by_group:
                raise KeyError(f"missing audit record for prompt_group {group}")
            invalid_ids = set(audit_by_group[group]["invalid_question_ids"])
            coverage_pass = bool(audit_by_group[group]["coverage_pass"])
            coverage_notes = audit_by_group[group]["notes"]
        else:
            invalid_ids = set()
            coverage = questions_by_group[group]["source_coverage"]
            coverage_pass = coverage["meaningful_character_coverage"] == 1.0
            coverage_notes = (
                "automatic schema-v9 contract validation only; "
                f"meaningful_character_coverage={coverage['meaningful_character_coverage']:.6f}"
            )
        frozen_questions = questions_by_group[group]["questions"]
        if not frozen_questions:
            results.append(
                {
                    "sample_id": row["sample_id"],
                    "prompt_group": group,
                    "generator": row.get("generator", ""),
                    "img_path": row["img_path"].replace("\\", "/"),
                    "coverage_pass": False,
                    "coverage_notes": "no pixel-verifiable frozen atomic questions",
                    "atomic_question_count": 0,
                    "atomic_invalid_count": 0,
                    "atomic_failure_count": 1,
                    "atomic_unavailability_reason": "no_valid_frozen_questions",
                    "atomic_mean_raw": None,
                    "atomic_min_raw": None,
                    "questions": [],
                }
            )
            print(
                f"{row_index + 1}/{len(rows)} {row['sample_id']} "
                "questions=0 no_valid_frozen_questions=1",
                flush=True,
            )
            continue
        question_records: list[dict[str, Any]] = []
        with Image.open(safe_image_path(args.image_root, row["img_path"])) as opened:
            image = opened.convert("RGB")
        for question in frozen_questions:
            if question["id"] in invalid_ids:
                continue
            try:
                scored = score_question(
                    model, processor, image, question["question"], yes_ids, no_ids
                )
                expected_probability = (
                    scored["normalized_yes_probability"]
                    if question["answer"] == "Yes"
                    else scored["normalized_no_probability"]
                )
                question_records.append(
                    {**question, **scored, "expected_answer_probability": expected_probability}
                )
            except Exception as error:
                failures.append(
                    {
                        "sample_id": row["sample_id"],
                        "prompt_group": group,
                        "question_id": question["id"],
                        "error": repr(error),
                    }
                )
        expected_scores = [item["expected_answer_probability"] for item in question_records]
        result = {
            "sample_id": row["sample_id"],
            "prompt_group": group,
            "generator": row.get("generator", ""),
            "img_path": row["img_path"].replace("\\", "/"),
            "coverage_pass": coverage_pass,
            "coverage_notes": coverage_notes,
            "atomic_question_count": len(question_records),
            "atomic_invalid_count": len(invalid_ids),
            "atomic_failure_count": sum(
                item["sample_id"] == row["sample_id"] for item in failures
            ),
            "atomic_mean_raw": sum(expected_scores) / len(expected_scores) if expected_scores else None,
            "atomic_min_raw": min(expected_scores) if expected_scores else None,
            "questions": question_records,
        }
        results.append(result)
        print(
            f"{row_index + 1}/{len(rows)} {row['sample_id']} questions={len(question_records)} "
            f"mean={result['atomic_mean_raw']} failures={result['atomic_failure_count']}",
            flush=True,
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
        "question_template": QUESTION_TEMPLATE,
        "question_template_name": args.question_template,
        "question_template_sha256": hashlib.sha256(QUESTION_TEMPLATE.encode("utf-8")).hexdigest(),
        "question_artifact": str(args.questions),
        "question_artifact_sha256": file_sha256(args.questions),
        "manifest_sha256": file_sha256(args.manifest),
        "question_audit": str(args.question_audit) if args.question_audit else None,
        "question_review_mode": (
            "prompt_only_audit" if args.question_audit else "automatic_schema_v9_contract"
        ),
        "yes_token_ids_deduplicated": yes_ids,
        "no_token_ids_deduplicated": no_ids,
        "load_seconds": load_seconds,
        "inference_peak_memory_bytes": torch.cuda.max_memory_allocated(),
        "results": results,
        "failures": failures,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}: results={len(results)}, failures={len(failures)}", flush=True)
    if failures:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
