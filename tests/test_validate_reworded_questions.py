import copy
import hashlib
import unittest
from scripts.regenerate_atomic_questions import QUESTION_PROMPT
from scripts.validate_reworded_questions import validate


class RewordedValidationTests(unittest.TestCase):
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
