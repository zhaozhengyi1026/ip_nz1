"""Fixed acquisition rules for resource-level and atomic-wrapper comparisons."""
import math


def signals(holistic_scores, original_atomic, original_wrapper_atomic,
            verification_wrapper_atomic, question_count):
    if len(holistic_scores) != 6 or any(
        not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1
        for value in holistic_scores):
        raise ValueError('six finite calibrated holistic scores required')
    if type(question_count) is not int or question_count < 0:
        raise ValueError('invalid atomic question count')
    for value in (original_atomic, original_wrapper_atomic, verification_wrapper_atomic):
        if value is not None and (not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1):
            raise ValueError('invalid available atomic score')
    first, second = holistic_scores[:2]
    target, disagreement = (first + second) / 2, abs(first - second)
    result = {'audited_score': target, 'original_disagreement': disagreement,
              'four_score_range_unrestricted': max(holistic_scores[:4]) - min(holistic_scores[:4]),
              'six_score_range_unrestricted': max(holistic_scores) - min(holistic_scores)}
    for calls, field in ((2, 'four_score_range_unrestricted'), (4, 'six_score_range_unrestricted')):
        eligible = original_atomic is not None and question_count >= calls
        result[f'holistic_{calls}_call_control'] = result[field] if eligible else disagreement
        result[f'atomic_{calls}_call_control'] = abs(target - original_atomic) if eligible else disagreement
    wrapper_available = original_wrapper_atomic is not None and verification_wrapper_atomic is not None
    result['original_wrapper_discrepancy'] = abs(target - original_wrapper_atomic) if wrapper_available else disagreement
    result['verification_wrapper_discrepancy'] = abs(target - verification_wrapper_atomic) if wrapper_available else disagreement
    return result
