#!/usr/bin/env python3
"""Generate source-grounded claims, then one atomic question per claim."""

from __future__ import annotations

import argparse
import json
import platform
import time
from pathlib import Path
from typing import Any

import torch
import transformers
from transformers import AutoProcessor, Qwen3VLForConditionalGeneration

try:
    from scripts.atomic_claims import (
        expand_quoted_text_claims,
        source_coverage,
        validate_claim_audit,
        validate_claims,
        validate_questions,
    )
    from scripts.generate_atomic_questions import parse_json_object, unique_prompts
except ModuleNotFoundError:  # Direct execution sets sys.path[0] to scripts/.
    from atomic_claims import expand_quoted_text_claims, source_coverage, validate_claim_audit, validate_claims, validate_questions
    from generate_atomic_questions import parse_json_object, unique_prompts


DEFAULT_MODEL = "Qwen/Qwen3-VL-8B-Instruct"
DEFAULT_REVISION = "0c351dd01ed87e9c1b53cbc748cba10e6187ff3b"
CLAIM_SYSTEM_PROMPT = """Extract every explicit requirement from a text-to-image prompt.
Use only the prompt. Do not infer image content. Include every named object, absence, count or plurality,
attribute, spatial/comparative relation, activity, visible text, medium, and style tag. Create a separate
object-presence claim for every named object even when it also appears in a relation. Split conjunctions
and compound descriptions into one claim per condition; the same source_text may support multiple claims.
An object-presence claim must be bare presence: do not put its color, material, number, style, or other
modifier in that claim. Make each modifier a separate attribute/count/style claim. A relation never replaces
the separate presence claims for either endpoint (for example, "eagle watches prey" needs eagle presence,
prey presence, and watching). Do not treat possessive viewpoint wording such as "a person's view" as proof
that the person is depicted.
For explicit absence, normalize the claim as a positive presence proposition and set answer to No (for
example, source 'no dog' -> claim 'A dog is present.', answer 'No'). All other claims use answer Yes.
Awkward grammar must be represented by its closest literal visual meaning, not silently dropped.
Each source_text must be a non-empty, case-sensitive, character-for-character contiguous substring copied
from the prompt. Set visually_verifiable=false for vague or non-visual requirements that cannot be answered
from pixels alone, retain them in the list, and explain why in invalid_reason. Never invent a visual proxy.
For valid claims set visually_verifiable=true and invalid_reason to an empty string.
Visible text is pixel-verifiable, but create text claims only when the prompt actually requests written words,
letters, a caption/title/sign, or quoted content; never reinterpret an ordinary descriptive phrase after
words such as 'for', 'of', or 'about' as visible text. Physical actions are pixel-verifiable. Treat style and
aesthetic descriptors such as futuristic, realistic, detailed, monochromatic, and camera/viewpoint terms as
valid visual claims. For viewpoint phrases, describe the camera/view relation directly; do not create a
meta-claim that a person's view or a shot is 'present'. A subject 'at/by/in' a location needs a separate
subject-location relation, not merely a claim that the location exists.
Sound, volume, smell, taste, intent, and purpose are not answerable from still-image pixels unless the prompt
also gives an explicit visible representation; retain such requirements as invalid instead of inventing one.
A presence claim never replaces an explicit relation or activity: "eagle watches prey" requires eagle
presence, prey presence, and the eagle-watches-prey activity, all three. An illustration for/of/about a named
concrete subject normally requires that subject's presence; do not discard the subject as mere purpose.
Return exactly one JSON object with no markdown:
{"claims":[{"id":"c01","source_text":"red fox","claim":"The fox is red.","answer":"Yes","type":"attribute","visually_verifiable":true,"invalid_reason":""}]}
Allowed types: object, count, attribute, relation, activity, text, style, other.
Use sequential ids c01, c02, ... and at most 20 claims."""
QUESTION_SYSTEM_PROMPT = """Convert each supplied source-grounded claim into exactly one concrete,
visually answerable yes/no question. Only valid claims are supplied. Do not add, omit, merge, split, or
reinterpret claims. Phrase each question so its correct answer is exactly the supplied answer. In particular,
when answer is No, ask a positive presence/property question and do not copy absence or negation into the
question. Preserve claim_id. Avoid ambiguous pronouns and vague phrases. Return exactly one
JSON object with no markdown:
{"questions":[{"claim_id":"c01","question":"Is the fox red?"}]}
Keep questions in the same order as the claims. Do not generate question ids; they are assigned by code."""
CLAIM_REPAIR_SYSTEM_PROMPT = """Audit and repair an extracted claim list against its original text-to-image
prompt. Return the complete corrected claim list, not a patch. Enforce all rules: every named object has its
own presence claim even if used in another claim; object presence is separate from count/plurality; text
presence is separate from exact text content; every conjunction or multi-attribute phrase is split into one
condition per claim; relations and activities are separate; every prompt requirement is retained. The same
exact source_text may support multiple claims. Explicit absence is a positive presence proposition with
answer No. Non-pixel-verifiable requirements stay in the list with visually_verifiable=false and a reason;
never invent a proxy. Each source_text is an exact case-sensitive contiguous prompt substring.
Do not duplicate normalized claims when an object is mentioned more than once. Never put no, not, none,
without, absent, missing, lack, or lacking in a normalized claim; encode absence only with answer No.
Style and aesthetic descriptors such as simple, detailed, realistic, and retro are pixel-verifiable and must
remain valid separate claims; futuristic, monochromatic, camera/viewpoint terms, and physical actions are
also pixel-verifiable. When quoted visible text appears, create both a text-presence claim and a
separate exact-text-content claim.
Only create visible-text claims when the prompt explicitly requests written words, letters, a caption/title/
sign, or quoted content. Do not reinterpret ordinary descriptive phrases after 'for', 'of', or 'about' as
text. For viewpoint phrases, encode the camera relation directly and remove meta-presence claims. A subject
at/by/in a location requires its own subject-location relation. Every explicit plurality word requires a
separate count claim in addition to a bare object-presence claim; never repeat words such as many/several in
the object-presence claim. Color and material adjectives never count as covered merely because they appear
inside an object name: each gets its own attribute claim. A relation never substitutes for either endpoint's
presence claim. Possessive viewpoint wording (for example, "a person's view") does not imply that the person
is visible. Sound, loudness, smell, taste, intent, and purpose are non-pixel-verifiable unless an explicit
visible representation is requested. A newly added endpoint-presence claim never replaces the original
relation/activity. Before returning, explicitly check every noun/object phrase, every modifier, and every
relation/activity against the output; all must remain as separate claims where required.
Return exactly one JSON object with no markdown and no root keys other than claims:
{"claims":[{"id":"c01","source_text":"red fox","claim":"A fox is present.","answer":"Yes","type":"object","visually_verifiable":true,"invalid_reason":""}]}
Use sequential c01, c02, ... ids and at most 20 claims."""
CLAIM_AUDIT_SYSTEM_PROMPT = """Audit a claim list against its original text-to-image prompt. Do not rewrite
the claims. Report only concrete semantic defects. Check every concrete noun/object phrase has a separate
bare presence claim; every explicit relation/activity remains represented in addition to endpoint presence;
every color, material, count, style, and other modifier is separate; text presence/content are separate;
non-visual requirements are invalid; viewpoint wording does not invent a visible person; and no requirement
is invented or duplicated. Use only exact source substrings from the prompt. Return one JSON object:
{"issues":[{"source_text":"eagle watches prey","problem":"missing_activity","required_fix":"Add the full eagle-watches-prey activity without removing either presence claim."}]}
Allowed problem values: missing_object_presence, missing_relation, missing_activity, merged_requirements,
wrong_visuality, invented_requirement, duplicate_semantics, other. Return {"issues":[]} only after checking
every prompt phrase against the claims."""


class StageValidationError(ValueError):
    def __init__(self, stage: str, raw_generation: str, cause: Exception):
        super().__init__(f"{stage} validation failed: {cause}")
        self.stage = stage
        self.raw_generation = raw_generation
        self.cause = repr(cause)


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    parser.add_argument("--max-claim-tokens", type=int, default=1536)
    parser.add_argument("--max-question-tokens", type=int, default=1536)
    parser.add_argument("--repeat-first", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    return parser.parse_args()


def generate_json(
    model: Qwen3VLForConditionalGeneration,
    processor: AutoProcessor,
    system_prompt: str,
    user_text: str,
    max_new_tokens: int,
) -> dict[str, Any]:
    messages = [
        {"role": "system", "content": [{"type": "text", "text": system_prompt}]},
        {"role": "user", "content": [{"type": "text", "text": user_text}]},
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
            **inputs, max_new_tokens=max_new_tokens, do_sample=False, use_cache=True
        )
    torch.cuda.synchronize()
    elapsed = time.perf_counter() - started
    generated_ids = generated[0, inputs["input_ids"].shape[-1] :]
    raw = processor.tokenizer.decode(generated_ids, skip_special_tokens=True)
    return {
        "value": parse_json_object(raw),
        "raw_generation": raw,
        "input_token_count": int(inputs["input_ids"].shape[-1]),
        "generated_token_count": int(generated_ids.shape[-1]),
        "inference_seconds": elapsed,
    }


def generate_one(
    model: Qwen3VLForConditionalGeneration,
    processor: AutoProcessor,
    prompt: str,
    max_claim_tokens: int,
    max_question_tokens: int,
) -> dict[str, Any]:
    claim_generation = generate_json(
        model,
        processor,
        CLAIM_SYSTEM_PROMPT,
        f"Text-to-image prompt:\n{prompt}",
        max_claim_tokens,
    )
    try:
        initial_claims = validate_claims(
            prompt, claim_generation["value"], enforce_semantic_contract=False
        )
    except Exception as error:
        raise StageValidationError("initial_claims", claim_generation["raw_generation"], error) from error
    claim_keys = (
        "id",
        "source_text",
        "claim",
        "answer",
        "type",
        "visually_verifiable",
        "invalid_reason",
    )
    candidate_claims: Any = [{key: claim[key] for key in claim_keys} for claim in initial_claims]
    repair_generations: list[dict[str, Any]] = []
    semantic_audit_generations: list[dict[str, Any]] = []
    validation_feedback: str | None = None
    claims: list[dict[str, Any]] | None = None
    deterministic_repairs: list[str] = []
    for repair_attempt in range(2):
        repair_input = json.dumps(
            {
                "prompt": prompt,
                "claims_to_repair": candidate_claims,
                "validation_error_to_fix": validation_feedback,
            },
            ensure_ascii=False,
        )
        repair_generation = generate_json(
            model,
            processor,
            CLAIM_REPAIR_SYSTEM_PROMPT,
            repair_input,
            max_claim_tokens,
        )
        repair_generations.append(
            {key: value for key, value in repair_generation.items() if key != "value"}
        )
        expanded_value, attempt_repairs = expand_quoted_text_claims(
            prompt, repair_generation["value"]
        )
        try:
            validated_claims = validate_claims(prompt, expanded_value)
        except Exception as error:
            if repair_attempt == 1:
                raise StageValidationError(
                    "claim_repair", repair_generation["raw_generation"], error
                ) from error
            validation_feedback = str(error)
            candidate_claims = repair_generation["value"].get("claims", candidate_claims)
            continue
        audit_input = json.dumps(
            {
                "prompt": prompt,
                "claims_to_audit": [
                    {key: claim[key] for key in claim_keys}
                    for claim in validated_claims
                ],
            },
            ensure_ascii=False,
        )
        audit_generation = generate_json(
            model,
            processor,
            CLAIM_AUDIT_SYSTEM_PROMPT,
            audit_input,
            max_claim_tokens,
        )
        semantic_audit_generations.append(
            {key: value for key, value in audit_generation.items() if key != "value"}
        )
        try:
            audit_issues = validate_claim_audit(prompt, audit_generation["value"])
        except Exception as error:
            raise StageValidationError(
                "semantic_audit", audit_generation["raw_generation"], error
            ) from error
        semantic_audit_generations[-1]["issues"] = audit_issues
        if audit_issues and repair_attempt == 0:
            candidate_claims = [
                {key: claim[key] for key in claim_keys}
                for claim in validated_claims
            ]
            validation_feedback = "Semantic audit issues to fix:\n" + json.dumps(
                audit_issues, ensure_ascii=False
            )
            continue
        if audit_issues:
            raise StageValidationError(
                "semantic_audit",
                audit_generation["raw_generation"],
                ValueError(f"semantic issues remain after repair: {audit_issues}"),
            )
        claims = validated_claims
        deterministic_repairs = attempt_repairs
        break
    assert claims is not None
    coverage = source_coverage(prompt, claims)
    question_input = json.dumps(
        [
            {key: claim[key] for key in ("id", "source_text", "claim", "answer", "type")}
            for claim in claims
            if claim["visually_verifiable"]
        ],
        ensure_ascii=False,
    )
    question_generation = generate_json(
        model,
        processor,
        QUESTION_SYSTEM_PROMPT,
        f"Claims:\n{question_input}",
        max_question_tokens,
    )
    try:
        questions = validate_questions(question_generation["value"], claims)
    except Exception as error:
        raise StageValidationError("questions", question_generation["raw_generation"], error) from error
    return {
        "initial_claims": initial_claims,
        "claims": claims,
        "source_coverage": coverage,
        "questions": questions,
        "claim_generation": {key: value for key, value in claim_generation.items() if key != "value"},
        "claim_repair_generations": repair_generations,
        "semantic_audit_generations": semantic_audit_generations,
        "deterministic_repairs": deterministic_repairs,
        "question_generation": {key: value for key, value in question_generation.items() if key != "value"},
    }


def main() -> None:
    args = parse_args()
    if not torch.cuda.is_available():
        raise RuntimeError("CUDA is required")
    torch.manual_seed(0)
    torch.cuda.manual_seed_all(0)
    prompts = unique_prompts(args.manifest)
    if args.limit is not None:
        if args.limit <= 0:
            raise ValueError("--limit must be positive")
        prompts = prompts[: args.limit]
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
            generated = generate_one(
                model,
                processor,
                item["prompt"],
                args.max_claim_tokens,
                args.max_question_tokens,
            )
            records.append({**item, **generated})
            print(
                f"{index + 1}/{len(prompts)} group={item['prompt_group']} "
                f"claims={len(generated['claims'])} coverage="
                f"{generated['source_coverage']['meaningful_character_coverage']:.3f}",
                flush=True,
            )
        except Exception as error:
            failure = {**item, "error": repr(error)}
            if isinstance(error, StageValidationError):
                failure.update(
                    {
                        "stage": error.stage,
                        "validation_cause": error.cause,
                        "raw_generation": error.raw_generation,
                    }
                )
            failures.append(failure)
            print(f"FAILED group={item['prompt_group']}: {error!r}", flush=True)

    repeat_check: dict[str, Any] | None = None
    if args.repeat_first and records:
        repeated = generate_one(
            model,
            processor,
            records[0]["prompt"],
            args.max_claim_tokens,
            args.max_question_tokens,
        )
        repeat_check = {
            "prompt_group": records[0]["prompt_group"],
            "same_claims": repeated["claims"] == records[0]["claims"],
            "same_questions": repeated["questions"] == records[0]["questions"],
        }

    artifact = {
        "schema_version": 8,
        "pipeline": "prompt_to_source_grounded_claims_to_questions",
        "model_id": args.model,
        "revision": args.revision,
        "dtype": "bfloat16",
        "device": torch.cuda.get_device_name(0),
        "python_version": platform.python_version(),
        "torch_version": torch.__version__,
        "transformers_version": transformers.__version__,
        "claim_system_prompt": CLAIM_SYSTEM_PROMPT,
        "claim_repair_system_prompt": CLAIM_REPAIR_SYSTEM_PROMPT,
        "claim_audit_system_prompt": CLAIM_AUDIT_SYSTEM_PROMPT,
        "question_system_prompt": QUESTION_SYSTEM_PROMPT,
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
