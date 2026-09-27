"""Pure validation helpers for source-grounded atomic claim/question generation."""

from __future__ import annotations

import re
from typing import Any


ALLOWED_TYPES = {"object", "count", "attribute", "relation", "activity", "text", "style", "other"}
ALLOWED_AUDIT_PROBLEMS = {
    "missing_object_presence",
    "missing_relation",
    "missing_activity",
    "merged_requirements",
    "wrong_visuality",
    "invented_requirement",
    "duplicate_semantics",
    "other",
}
NEGATION_PATTERN = re.compile(r"\b(?:no|not|none|without|absent|missing|lacks?|lacking)\b", re.IGNORECASE)
PLURALITY_PATTERN = re.compile(
    r"\b(?:several|many|some|multiple|numerous)\b|\ba\s+(?:pair|large quantity)\b",
    re.IGNORECASE,
)
TYPE_ALIASES = {"text_content": "text", "text_presence": "text"}
TEXT_PRESENCE_PATTERN = re.compile(
    r"\b(?:text|letters?|words?|caption|title|sign)\b.*\b(?:present|visible|appears?|shown|displayed)\b"
    r"|\b(?:has|contains?|shows?|displays?)\b.*\b(?:text|letters?|words?|caption|title)\b",
    re.IGNORECASE,
)


def expand_quoted_text_claims(
    prompt: str, value: dict[str, Any]
) -> tuple[dict[str, Any], list[str]]:
    """Deterministically ensure separate presence/content claims for quoted visible text."""
    if set(value) != {"claims"} or not isinstance(value["claims"], list):
        return value, []
    claims = [dict(item) for item in value["claims"]]
    repairs: list[str] = []
    for item in claims:
        original_type = item.get("type")
        if original_type in TYPE_ALIASES:
            item["type"] = TYPE_ALIASES[original_type]
            repairs.append(f"normalized type {original_type} to {item['type']}")
    for match in re.finditer(r"(['\"])(.+?)\1", prompt):
        quoted = match.group(0)
        content = match.group(2)
        # A model occasionally labels a generic text-presence proposition as an
        # attribute (for example, "The blackboard has text on it").  Presence is
        # semantic, not type-specific, so consider every claim here.  Exact
        # content still has to be represented by a text claim.
        text_claims = [item for item in claims if item.get("type") == "text"]
        has_content = any(
            content.casefold() in str(item.get("claim", "")).casefold()
            for item in text_claims
        )
        has_presence = any(
            TEXT_PRESENCE_PATTERN.search(str(item.get("claim", "")))
            and content.casefold() not in str(item.get("claim", "")).casefold()
            for item in claims
        )
        if not has_presence:
            claims.append(
                {
                    "id": "",
                    "source_text": quoted,
                    "claim": "Visible text is present.",
                    "answer": "Yes",
                    "type": "text",
                    "visually_verifiable": True,
                    "invalid_reason": "",
                }
            )
            repairs.append(f"added text-presence claim for {quoted}")
        if not has_content:
            claims.append(
                {
                    "id": "",
                    "source_text": quoted,
                    "claim": f"The visible text reads {quoted}.",
                    "answer": "Yes",
                    "type": "text",
                    "visually_verifiable": True,
                    "invalid_reason": "",
                }
            )
            repairs.append(f"added exact-text claim for {quoted}")
    # Bare phrases are sometimes interpreted as requested visible text even
    # without quotation marks in the prompt. Preserve that interpretation but
    # add the protocol-required generic presence proposition.
    text_claims = [item for item in claims if item.get("type") == "text"]
    has_exact_unquoted_content = any(
        re.search(r"(?:reads?|says?|phrase|text)\b.*['\"]", str(item.get("claim", "")), re.IGNORECASE)
        for item in text_claims
    )
    has_generic_presence = any(
        TEXT_PRESENCE_PATTERN.search(str(item.get("claim", "")))
        and not re.search(r"['\"]", str(item.get("claim", "")))
        for item in claims
    )
    if has_exact_unquoted_content and not has_generic_presence and not re.search(r"(['\"])(.+?)\1", prompt):
        source = next(item["source_text"] for item in text_claims)
        claims.append(
            {
                "id": "",
                "source_text": source,
                "claim": "Visible text is present.",
                "answer": "Yes",
                "type": "text",
                "visually_verifiable": True,
                "invalid_reason": "",
            }
        )
        repairs.append("added generic text-presence claim for unquoted exact text")
    for index, item in enumerate(claims, start=1):
        item["id"] = f"c{index:02d}"
    return {"claims": claims}, repairs


def validate_claims(
    prompt: str,
    value: dict[str, Any],
    max_claims: int = 20,
    enforce_semantic_contract: bool = True,
) -> list[dict[str, Any]]:
    if set(value) != {"claims"} or not isinstance(value["claims"], list):
        raise ValueError("JSON root must contain only a claims list")
    items = value["claims"]
    if not 1 <= len(items) <= max_claims:
        raise ValueError(f"claim count outside [1, {max_claims}]: {len(items)}")

    claims: list[dict[str, Any]] = []
    normalized_claims: set[str] = set()
    for index, item in enumerate(items, start=1):
        required = {
            "id",
            "source_text",
            "claim",
            "answer",
            "type",
            "visually_verifiable",
            "invalid_reason",
        }
        if not isinstance(item, dict) or set(item) != required:
            raise ValueError(f"claim {index} has invalid keys")
        expected_id = f"c{index:02d}"
        if item["id"] != expected_id:
            raise ValueError(f"claim {index} id must be {expected_id}")
        source = item["source_text"]
        if not isinstance(source, str) or not source:
            raise ValueError(f"claim {index} source_text is empty")
        start = prompt.find(source)
        if start < 0:
            raise ValueError(f"claim {index} source_text is not an exact prompt substring: {source!r}")
        if not isinstance(item["claim"], str) or not item["claim"].strip():
            raise ValueError(f"claim {index} normalized claim is empty")
        normalized_claim = item["claim"].strip()
        if enforce_semantic_contract and NEGATION_PATTERN.search(normalized_claim):
            raise ValueError(
                f"claim {index} contains explicit negation; use a positive proposition and encode polarity in answer"
            )
        dedup_key = re.sub(r"\W+", " ", normalized_claim.casefold()).strip()
        if enforce_semantic_contract and dedup_key in normalized_claims:
            raise ValueError(f"claim {index} duplicates an earlier normalized claim")
        normalized_claims.add(dedup_key)
        if item["answer"] not in {"Yes", "No"}:
            raise ValueError(f"claim {index} answer is not Yes or No")
        if item["type"] not in ALLOWED_TYPES:
            raise ValueError(f"claim {index} has unsupported type: {item['type']}")
        if not isinstance(item["visually_verifiable"], bool):
            raise ValueError(f"claim {index} visually_verifiable is not boolean")
        if not isinstance(item["invalid_reason"], str):
            raise ValueError(f"claim {index} invalid_reason is not a string")
        reason = item["invalid_reason"].strip()
        if item["visually_verifiable"] and reason:
            raise ValueError(f"claim {index} is valid but has an invalid_reason")
        if not item["visually_verifiable"] and not reason:
            raise ValueError(f"claim {index} is invalid but has no invalid_reason")
        claims.append(
            {
                "id": expected_id,
                "source_text": source,
                "source_start": start,
                "source_end": start + len(source),
                "claim": normalized_claim,
                "answer": item["answer"],
                "type": item["type"],
                "visually_verifiable": item["visually_verifiable"],
                "invalid_reason": reason,
            }
        )
    quoted_text = re.findall(r"(['\"])(.+?)\1", prompt)
    if enforce_semantic_contract and quoted_text:
        for _, content in quoted_text:
            has_content = any(
                claim["type"] == "text"
                and content.casefold() in claim["claim"].casefold()
                for claim in claims
            )
            has_presence = any(
                TEXT_PRESENCE_PATTERN.search(claim["claim"])
                and content.casefold() not in claim["claim"].casefold()
                for claim in claims
            )
            if not has_presence or not has_content:
                raise ValueError(
                    "prompt with quoted visible text requires separate text-presence and exact-content claims"
                )
    if enforce_semantic_contract:
        for match in PLURALITY_PATTERN.finditer(prompt):
            count_claims = [
                claim
                for claim in claims
                if claim["type"] == "count"
                and claim["source_start"] <= match.start()
                and claim["source_end"] >= match.end()
            ]
            if not count_claims:
                raise ValueError(
                    f"explicit plurality {match.group(0)!r} requires a separate count claim"
                )
            overlapping_object_claims = [
                claim
                for claim in claims
                if claim["type"] == "object"
                and claim["source_start"] <= match.start()
                and claim["source_end"] >= match.end()
            ]
            if any(
                PLURALITY_PATTERN.search(claim["claim"])
                for claim in overlapping_object_claims
            ):
                raise ValueError(
                    f"explicit plurality {match.group(0)!r} must not be repeated in an object-presence claim"
                )
    return claims


def source_coverage(prompt: str, claims: list[dict[str, Any]]) -> dict[str, Any]:
    def mask(selected: list[dict[str, Any]]) -> list[bool]:
        result = [False] * len(prompt)
        for claim in selected:
            for index in range(claim["source_start"], claim["source_end"]):
                result[index] = True
        return result

    covered = mask(claims)
    valid_covered = mask([claim for claim in claims if claim["visually_verifiable"]])

    meaningful = [index for index, char in enumerate(prompt) if char.isalnum()]
    covered_count = sum(covered[index] for index in meaningful)
    fragments = [
        match.group(0).strip(" ,.;:-_")
        for match in re.finditer(r"[^,;]+", prompt)
        if any(char.isalnum() and not covered[index] for index, char in enumerate(prompt[match.start():match.end()], match.start()))
    ]
    return {
        "meaningful_character_count": len(meaningful),
        "covered_meaningful_character_count": covered_count,
        "meaningful_character_coverage": covered_count / len(meaningful) if meaningful else 1.0,
        "valid_claim_meaningful_character_coverage": (
            sum(valid_covered[index] for index in meaningful) / len(meaningful) if meaningful else 1.0
        ),
        "uncovered_fragments": [fragment for fragment in fragments if fragment],
        "valid_claim_count": sum(claim["visually_verifiable"] for claim in claims),
        "invalid_claim_count": sum(not claim["visually_verifiable"] for claim in claims),
    }


def validate_questions(
    value: dict[str, Any], claims: list[dict[str, Any]]
) -> list[dict[str, str]]:
    if set(value) != {"questions"} or not isinstance(value["questions"], list):
        raise ValueError("JSON root must contain only a questions list")
    items = value["questions"]
    valid_claims = [claim for claim in claims if claim["visually_verifiable"]]
    if len(items) != len(valid_claims):
        raise ValueError(
            f"question count {len(items)} does not match valid claim count {len(valid_claims)}"
        )
    claims_by_id = {claim["id"]: claim for claim in valid_claims}
    invalid_ids = {claim["id"] for claim in claims if not claim["visually_verifiable"]}
    seen: set[str] = set()
    questions: list[dict[str, str]] = []
    for index, item in enumerate(items, start=1):
        if not isinstance(item, dict) or set(item) != {"claim_id", "question"}:
            raise ValueError(f"question {index} has invalid keys")
        expected_id = f"a{index:02d}"
        claim_id = item["claim_id"]
        if claim_id in invalid_ids:
            raise ValueError(f"question {index} references invalid claim: {claim_id}")
        if claim_id not in claims_by_id:
            raise ValueError(f"question {index} references unknown claim: {claim_id}")
        expected_claim_id = valid_claims[index - 1]["id"]
        if claim_id != expected_claim_id:
            raise ValueError(
                f"question {index} must reference {expected_claim_id}, got {claim_id}"
            )
        if claim_id in seen:
            raise ValueError(f"claim is mapped more than once: {claim_id}")
        if not isinstance(item["question"], str) or not item["question"].strip().endswith("?"):
            raise ValueError(f"question {index} is not a non-empty question")
        if NEGATION_PATTERN.search(item["question"]):
            raise ValueError(
                f"question {index} contains explicit negation; expected-answer polarity must stay in answer"
            )
        seen.add(claim_id)
        claim = claims_by_id[claim_id]
        questions.append(
            {
                "id": expected_id,
                "claim_id": claim_id,
                "question": item["question"].strip(),
                "answer": claim["answer"],
                "type": claim["type"],
            }
        )
    missing = set(claims_by_id) - seen
    if missing:
        raise ValueError(f"claims without questions: {sorted(missing)}")
    return questions


def validate_claim_audit(prompt: str, value: dict[str, Any]) -> list[dict[str, str]]:
    """Validate a source-grounded semantic issue list produced by the audit stage."""
    if set(value) != {"issues"} or not isinstance(value["issues"], list):
        raise ValueError("audit JSON root must contain only an issues list")
    if len(value["issues"]) > 20:
        raise ValueError("audit issue count exceeds 20")
    issues: list[dict[str, str]] = []
    for index, item in enumerate(value["issues"], start=1):
        if not isinstance(item, dict) or set(item) != {"source_text", "problem", "required_fix"}:
            raise ValueError(f"audit issue {index} has invalid keys")
        source = item["source_text"]
        if not isinstance(source, str) or not source or source not in prompt:
            raise ValueError(f"audit issue {index} source_text is not an exact prompt substring")
        if item["problem"] not in ALLOWED_AUDIT_PROBLEMS:
            raise ValueError(f"audit issue {index} has unsupported problem type")
        required_fix = item["required_fix"]
        if not isinstance(required_fix, str) or not required_fix.strip():
            raise ValueError(f"audit issue {index} required_fix is empty")
        issues.append(
            {
                "source_text": source,
                "problem": item["problem"],
                "required_fix": required_fix.strip(),
            }
        )
    return issues
