import copy
import hashlib
import unittest
from scripts.regenerate_atomic_questions import QUESTION_PROMPT
from scripts.validate_reworded_questions import validate


class RewordedValidationTests(unittest.TestCase):
    def successful_fixture(self):
        claim = dict(id='c01', source_text='red fox', claim='The fox is red.', answer='Yes',
                     type='attribute', visually_verifiable=True, invalid_reason='')
        question = dict(id='a01', claim_id='c01', question='Is the fox red?', answer='Yes', type='attribute')
        record = dict(prompt_group='p1', prompt='red fox', claims=[claim], questions=[question])
        source = dict(records=[record], failures=[])
        attempt = dict(prompt_group='p1', raw_generation='{"questions":[{"claim_id":"c01","question":"Is the fox red?"}]}',
                       input_token_count=100, generated_token_count=20, inference_seconds=1.0)
        output = dict(source_questions_sha256='fixed', human_labels_read=False,
                      question_system_prompt=QUESTION_PROMPT,
                      question_system_prompt_sha256=hashlib.sha256(QUESTION_PROMPT.encode()).hexdigest(),
                      schema_version=9, records=[dict(record, question_generation=copy.deepcopy(attempt))],
                      failures=[], generation_attempts=[dict(attempt, valid=True)])
        return source, output

    def test_complete_success(self):
        source, output = self.successful_fixture()
        report = validate(source, output, 'fixed')
        self.assertEqual(report['questions'], 1)
        self.assertEqual(report['identical_question_texts'], 1)

    def test_changed_claim_rejected(self):
        source, output = self.successful_fixture()
        output = copy.deepcopy(output)
        output['records'][0]['claims'][0]['claim'] = 'The fox is blue.'
        with self.assertRaises(ValueError):
            validate(source, output, 'fixed')

    def test_wrong_expected_answer_rejected(self):
        source, output = self.successful_fixture()
        output = copy.deepcopy(output)
        output['records'][0]['questions'][0]['answer'] = 'No'
        with self.assertRaises(ValueError):
            validate(source, output, 'fixed')

    def test_attempt_status_rejected(self):
        source, output = self.successful_fixture()
        output['generation_attempts'][0]['valid'] = False
        with self.assertRaises(ValueError):
            validate(source, output, 'fixed')

    def fixture(self):
        source = {'records': [], 'failures': [{'prompt_group': 'p1', 'error': 'missing claims'}]}
        output = dict(source_questions_sha256='fixed', human_labels_read=False,
                      question_system_prompt=QUESTION_PROMPT,
                      question_system_prompt_sha256=hashlib.sha256(QUESTION_PROMPT.encode()).hexdigest(),
                      schema_version=9, records=[], failures=copy.deepcopy(source['failures']),
                      generation_attempts=[])
        return source, output

    def test_inherited_missingness_preserved(self):
        source, output = self.fixture()
        report = validate(source, output, 'fixed')
        self.assertEqual(report['inherited_failed_groups'], 1)
        self.assertEqual(report['new_failed_groups'], 0)

    def test_missing_group_rejected(self):
        source, output = self.fixture()
        output['failures'] = []
        with self.assertRaises(ValueError):
            validate(source, output, 'fixed')

    def test_changed_failure_rejected(self):
        source, output = self.fixture()
        output['failures'][0]['error'] = 'rewritten'
        with self.assertRaises(ValueError):
            validate(source, output, 'fixed')
