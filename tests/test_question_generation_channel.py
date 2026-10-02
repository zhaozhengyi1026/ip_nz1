import hashlib
import json
import unittest
from scripts.question_generation_channel import channel, verify_mapping
from scripts.regenerate_atomic_questions import QUESTION_PROMPT


class QuestionChannelTests(unittest.TestCase):
    def fixture(self):
        questions = dict(question_system_prompt=QUESTION_PROMPT,
                         question_system_prompt_sha256=hashlib.sha256(QUESTION_PROMPT.encode()).hexdigest(),
                         pipeline='frozen_claims_to_reworded_questions', human_labels_read=False,
                         model_id='Qwen/Qwen3-VL-8B-Instruct', revision='0c351dd01ed87e9c1b53cbc748cba10e6187ff3b')
        data = json.dumps(questions).encode()
        scoring = dict(results=[{'questions': []}], model_id=questions['model_id'], revision=questions['revision'],
                       question_template='original wrapper', question_artifact_sha256=hashlib.sha256(data).hexdigest())
        return scoring, data

    def test_bound_channel(self):
        scoring, data = self.fixture()
        receipt = {'question_generation_channel': channel(scoring, data)}
        verify_mapping(receipt, scoring, data)

    def test_old_receipt_cannot_silently_apply(self):
        scoring, data = self.fixture()
        with self.assertRaises(ValueError):
            verify_mapping({}, scoring, data)

    def test_other_question_artifact_rejected(self):
        scoring, data = self.fixture()
        scoring['question_artifact_sha256'] = 'wrong'
        with self.assertRaises(ValueError):
            channel(scoring, data)

    def test_other_answer_wrapper_rejected(self):
        scoring, data = self.fixture()
        receipt = {'question_generation_channel': channel(scoring, data)}
        scoring['question_template'] = 'different wrapper'
        with self.assertRaises(ValueError):
            verify_mapping(receipt, scoring, data)
