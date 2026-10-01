"""Fixed label-free acquisition signals for exploratory compute comparisons."""
import math


def acquisition_signals(original_first, original_second, alternative_first,
                        alternative_second, qwen_atomic, gemma_atomic,
                        question_count, paired_atomic_unavailable=False):
    holistic = (original_first, original_second, alternative_first, alternative_second)
    if any(not math.isfinite(value) or not 0 <= value <= 1 for value in holistic):
        raise ValueError("holistic scores must be finite calibrated probabilities")
    if not isinstance(question_count, int) or question_count < 0:
        raise ValueError("question count must be a nonnegative integer")
    target = (original_first + original_second) / 2
    disagreement = abs(original_first - original_second)
    four_range = max(holistic) - min(holistic)
    result = {"audited_score": target, "original_disagreement": disagreement,
              "alternative_disagreement": abs(alternative_first - alternative_second),
              "four_score_range": four_range}
    if paired_atomic_unavailable:
        result.update(qwen_backend_discrepancy=disagreement,
                      gemma_backend_discrepancy=disagreement)
    else:
        for value in (qwen_atomic, gemma_atomic):
            if value is None or not math.isfinite(value) or not 0 <= value <= 1:
                raise ValueError("available atomic score must be finite and in [0,1]")
        result.update(qwen_backend_discrepancy=abs(target - qwen_atomic),
                      gemma_backend_discrepancy=abs(target - gemma_atomic))
    # The compute comparison retains original Qwen discrepancy. Backend
    # missingness is compared separately, so Gemma abstention must not suppress
    # an otherwise available Qwen signal in the compute comparison.
    if question_count < 2 or qwen_atomic is None:
        result.update(call_budget_holistic=disagreement, call_budget_atomic=disagreement)
    else:
        if not math.isfinite(qwen_atomic) or not 0 <= qwen_atomic <= 1:
            raise ValueError("invalid Qwen atomic score")
        result.update(call_budget_holistic=four_range,
                      call_budget_atomic=abs(target - qwen_atomic))
    return result
