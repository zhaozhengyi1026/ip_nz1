"""Bind new calibration maps to model, revision, scoring type and template."""
import hashlib


def identity(artifact):
    results = artifact['results']
    kinds = {'atomic' if 'questions' in row else 'holistic' for row in results}
    if len(kinds) != 1:
        raise ValueError('empty or mixed scoring channel')
    template = artifact['question_template']
    return {'model_id': artifact['model_id'], 'revision': artifact['revision'],
            'scoring_type': next(iter(kinds)),
            'question_template_sha256': hashlib.sha256(template.encode('utf-8')).hexdigest()}


def verify_binding(receipt, artifact):
    # Historical receipts predate channel binding; their separate independent
    # verifier reconstructs identity from the development source artifact.
    if 'channel_identity' in receipt and receipt['channel_identity'] != identity(artifact):
        raise ValueError('calibration channel identity mismatch')
