"""Label-free full-question-set availability for exploratory backend comparisons."""
import math
import re


def unavailable_reasons(row, mass_threshold=0.5):
    if not 0 <= mass_threshold <= 1:
        raise ValueError("mass threshold must be in [0,1]")
    reasons = []
    questions = row.get("questions", [])
    if not questions:
        reasons.append("no_valid_questions")
    if row.get("atomic_failure_count", 0):
        reasons.append("runtime_failure")
    for question in questions:
        mass = question.get("yes_no_total_probability_mass")
        if not isinstance(mass, (int, float)) or not math.isfinite(mass) or not 0 <= mass <= 1:
            raise ValueError("answer probability mass must be finite and in [0,1]")
        if mass < mass_threshold:
            reasons.append("low_answer_mass")
        if not re.match(r"^(yes|no)\b", question.get("generated_text", "").strip(), re.I):
            reasons.append("nonbinary_first_word")
    return sorted(set(reasons))


def paired_unavailable_ids(first, second, mass_threshold=0.5):
    def index(rows):
        result = {row["sample_id"]: row for row in rows}
        if len(result) != len(rows):
            raise ValueError("duplicate sample IDs")
        return result
    left, right = index(first), index(second)
    if left.keys() != right.keys():
        raise ValueError("backend sample ID mismatch")
    return {sample_id for sample_id in left
            if unavailable_reasons(left[sample_id], mass_threshold)
            or unavailable_reasons(right[sample_id], mass_threshold)}
