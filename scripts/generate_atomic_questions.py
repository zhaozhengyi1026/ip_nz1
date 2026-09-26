#!/usr/bin/env python3
"""Generate and validate prompt-only atomic questions for a manifest."""

from __future__ import annotations

import argparse
import csv
import json
import platform
import re
import time
from pathlib import Path
from typing import Any

import torch
import transformers
from transformers import AutoProcessor, Qwen3VLForConditionalGeneration


DEFAULT_MODEL = "Qwen/Qwen3-VL-8B-Instruct"
DEFAULT_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
ALLOWED_TYPES = {"object", "count", "attribute", "relation", "activity", "text", "style", "other"}
SYSTEM_PROMPT = """You exhaustively decompose a text-to-image prompt into atomic, visually verifiable yes/no questions.
Use only facts explicitly stated in the prompt. Do not see or infer anything about an image.
Cover every explicit object and every count, color, material, attribute, spatial relation, comparison,
activity, visible text, medium, and style modifier. Treat comma-separated style tags as requirements.
Include a count question for explicit or vague plurality such as "two", "several", or "many".
For awkward grammar, use the closest literal visual interpretation and do not silently drop a clause.
Avoid vague questions such as "Is there manipulation?"; turn a tag into a concrete visual/style check.
Before answering, silently map every meaningful prompt phrase to at least one question and check for omissions.
Each question should test one condition whenever possible and should not use an ambiguous pronoun.
Expected answers may be Yes or No.
Return exactly one JSON object and no markdown or explanation, with this schema:
{"questions":[{"id":"a01","question":"Is there a puffin?","answer":"Yes","type":"object"}]}
Allowed type values: object, count, attribute, relation, activity, text, style, other.
Use sequential ids a01, a02, ... and at most 12 questions."""


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--max-new-tokens", type=int, default=768)
    parser.add_argument("--repeat-first", action="store_true")
    return parser.parse_args()


def unique_prompts(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    required = {"prompt_group", "prompt"}
    if not rows or not required.issubset(rows[0]):
        raise ValueError(f"manifest must contain columns: {sorted(required)}")
    prompts: dict[str, str] = {}
    for row in rows:
        group, prompt = row["prompt_group"], row["prompt"]
        if group in prompts and prompts[group] != prompt:
            raise ValueError(f"prompt_group {group} maps to multiple prompt strings")
        prompts[group] = prompt
    return [{"prompt_group": group, "prompt": prompt} for group, prompt in prompts.items()]


def parse_json_object(raw: str) -> dict[str, Any]:
    cleaned = raw.strip()
    cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned, flags=re.IGNORECASE)
    cleaned = re.sub(r"\s*```$", "", cleaned)
    start = cleaned.find("{")
    if start < 0:
        raise ValueError("generated text contains no JSON object")
    value, end = json.JSONDecoder().raw_decode(cleaned[start:])
    if cleaned[start + end :].strip():
        raise ValueError("generated text contains trailing non-JSON content")
    if not isinstance(value, dict):
        raise ValueError("generated JSON root is not an object")
    return value


def validate_questions(value: dict[str, Any]) -> list[dict[str, str]]:
    if set(value) != {"questions"} or not isinstance(value["questions"], list):
        raise ValueError("JSON root must contain only a questions list")
    questions = value["questions"]
    if not 1 <= len(questions) <= 12:
        raise ValueError(f"question count outside [1, 12]: {len(questions)}")
    validated: list[dict[str, str]] = []
    for index, item in enumerate(questions, start=1):
        if not isinstance(item, dict) or set(item) != {"id", "question", "answer", "type"}:
            raise ValueError(f"question {index} has invalid keys")
        expected_id = f"a{index:02d}"
        if item["id"] != expected_id:
            raise ValueError(f"question {index} id must be {expected_id}")
        if not isinstance(item["question"], str) or not item["question"].strip().endswith("?"):
            raise ValueError(f"question {index} is not a non-empty question")
        if item["answer"] not in {"Yes", "No"}:
            raise ValueError(f"question {index} answer is not Yes or No")
        if item["type"] not in ALLOWED_TYPES:
            raise ValueError(f"question {index} has unsupported type: {item['type']}")
        validated.append({key: str(item[key]).strip() for key in ("id", "question", "answer", "type")})
    return validated


def generate_one(
    model: Qwen3VLForConditionalGeneration,
    processor: AutoProcessor,
    prompt: str,
    max_new_tokens: int,
) -> dict[str, Any]:
    messages = [
        {"role": "system", "content": [{"type": "text", "text": SYSTEM_PROMPT}]},
        {
            "role": "user",
            "content": [{"type": "text", "text": f"Text-to-image prompt:\n{prompt}"}],
        },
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
            max_new_tokens=max_new_tokens,
            do_sample=False,
            use_cache=True,
        )
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - started
    generated_ids = generated[0, inputs["input_ids"].shape[-1] :]
    raw = processor.tokenizer.decode(generated_ids, skip_special_tokens=True)
    questions = validate_questions(parse_json_object(raw))
    return {
        "questions": questions,
        "raw_generation": raw,
        "input_token_count": int(inputs["input_ids"].shape[-1]),
        "generated_token_count": int(generated_ids.shape[-1]),
        "inference_seconds": elapsed,
    }


def main() -> None:
    args = parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required")
    torch.manual_seed(0)
    torch.cuda.manual_seed_all(0)
    prompts = unique_prompts(args.manifest)
    load_started = time.perf_counter()
    processor = AutoProcessor.from_pretrained(args.model, revision=args.revision)
    model = Qwen3VLForConditionalGeneration.from_pretrained(
        args.model,
        revision=args.revision,
        dtype=torch.bfloat16,
        device_map="cuda:0",
    ).eval()
    torch.cuda.synchronize()
    load_seconds = time.perf_counter() - load_started
    torch.cuda.reset_peak_memory_stats()

    records: list[dict[str, Any]] = []
    failures: list[dict[str, Any]] = []
    for index, item in enumerate(prompts):
        try:
            generated = generate_one(model, processor, item["prompt"], args.max_new_tokens)
            record = {**item, **generated}
            records.append(record)
            print(
                f"{index + 1}/{len(prompts)} group={item['prompt_group']} "
                f"questions={len(record['questions'])} tokens={record['generated_token_count']} "
                f"seconds={record['inference_seconds']:.3f}",
                flush=True,
            )
        except Exception as error:
            failures.append({**item, "error": repr(error)})
            print(f"FAILED group={item['prompt_group']}: {error!r}", flush=True)

    repeat_check: dict[str, Any] | None = None
    if args.repeat_first and records:
        repeated = generate_one(model, processor, records[0]["prompt"], args.max_new_tokens)
        repeat_check = {
            "prompt_group": records[0]["prompt_group"],
            "same_raw_generation": repeated["raw_generation"] == records[0]["raw_generation"],
            "same_validated_questions": repeated["questions"] == records[0]["questions"],
        }

    artifact = {
        "schema_version": 1,
        "model_id": args.model,
        "revision": args.revision,
        "dtype": "bfloat16",
        "device": torch.cuda.get_device_name(0),
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "system_prompt": SYSTEM_PROMPT,
        "max_new_tokens": args.max_new_tokens,
        "load_seconds": load_seconds,
        "inference_peak_memory_bytes": torch.cuda.max_memory_allocated(),
        "determinism_repeat": repeat_check,
        "records": records,
        "failures": failures,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(artifact, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote {args.output}: records={len(records)}, failures={len(failures)}", flush=True)
    if failures:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
