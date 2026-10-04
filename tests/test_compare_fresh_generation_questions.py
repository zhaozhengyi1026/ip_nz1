import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from compare_fresh_generation_questions import compare


class ComparisonTests(unittest.TestCase):
    def fixture(self):
        question = {'question': 'Is a cat present?', 'answer': 'Yes'}
        cohort = {'samples': [dict(prompt_group=str(i), prompt='cat', questions=[copy.deepcopy(question)]) for i in range(64)]}
        groups = [dict(prompt_group=str(i), prompt='cat', status='success',
                       generation_attempt_seconds=1., result={'questions': [copy.deepcopy(question)]}) for i in range(64)]
        return copy.deepcopy(cohort), copy.deepcopy(groups)

    def test_field_change_and_failed_cost_retained(self):
        cohort, groups = self.fixture()
        groups[0]['result']['questions'][0]['answer'] = 'No'
        groups[1].update(status='failure', error='validation', generation_attempt_seconds=7.)
        report, _ = compare(cohort, groups)
        self.assertEqual(report['counts']['changed_questions'], 1)
        self.assertEqual(report['counts']['exact_questions'], 62)
        self.assertEqual(report['failed_attempts']['total_seconds'], 7.)
        self.assertEqual(report['all_attempts']['total_seconds'], 70.)

    def test_duplicate_rejected(self):
        cohort, groups = self.fixture()
        groups[-1]['prompt_group'] = '0'
        with self.assertRaises(ValueError):
            compare(cohort, groups)

    def test_prompt_drift_rejected(self):
        cohort, groups = self.fixture()
        groups[0]['prompt'] = 'dog'
        with self.assertRaises(ValueError):
            compare(cohort, groups)
