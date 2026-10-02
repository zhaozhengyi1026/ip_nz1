"""Bind a scoring/calibration channel to the question-generation intervention."""
import hashlib
import json
try:
    from .exploratory_channel_identity import identity
    from .regenerate_atomic_questions import QUESTION_PROMPT
except ImportError:
    from exploratory_channel_identity import identity
    from regenerate_atomic_questions import QUESTION_PROMPT


def channel(scoring, question_bytes):
    questions = json.loads(question_bytes)
    hashes = {hashlib.sha256(value).hexdigest() for value in
              (question_bytes, question_bytes.replace(b'\r\n', b'\n'))}
    if scoring.get('question_artifact_sha256') not in hashes:
        raise ValueError('scoring questions are not the supplied artifact')
    expected = hashlib.sha256(QUESTION_PROMPT.encode()).hexdigest()
    if questions.get('question_system_prompt') != QUESTION_PROMPT or questions.get('question_system_prompt_sha256') != expected:
        raise ValueError('unexpected question-generation instruction')
    if questions.get('pipeline') != 'frozen_claims_to_reworded_questions' or questions.get('human_labels_read') is not False:
        raise ValueError('not a frozen-claim rewording channel')
    if (questions.get('model_id'), questions.get('revision')) != (
            'Qwen/Qwen3-VL-8B-Instruct', '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b'):
        raise ValueError('unexpected question generator revision')
    result = identity(scoring)
    if result['scoring_type'] != 'atomic':
        raise ValueError('atomic scoring required')
    return dict(**result, question_generation_prompt_sha256=expected,
                question_generation_model_id=questions['model_id'],
                question_generation_revision=questions['revision'],
                question_generation_pipeline=questions['pipeline'])


def verify_mapping(receipt, scoring, question_bytes):
    if receipt.get('question_generation_channel') != channel(scoring, question_bytes):
        raise ValueError('calibration question-generation channel mismatch')
