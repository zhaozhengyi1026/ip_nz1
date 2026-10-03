import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('canary_check',
    Path(__file__).resolve().parents[1] / 'scripts/check_expanded_vlm_canary.py')
checker = importlib.util.module_from_spec(spec)
spec.loader.exec_module(checker)


class CanaryOutputTests(unittest.TestCase):
    def fixture(self):
        receipt = {'sample_ids': list('abcd'), 'human_labels_read': False}
        rows = [dict(sample_id=k, yes_probability=.2, no_probability=.3,
                     yes_no_mass=.5, normalized_yes=.4, answer='Yes', inference_seconds=1)
                for k in 'abcd']
        return receipt, rows

    def test_valid_but_not_semantic_certification(self):
        result = checker.validate(*self.fixture())
        self.assertTrue(result['numerical_and_format_checks_pass'])
        self.assertFalse(result['semantic_accuracy_certified'])

    def test_missing_and_duplicate(self):
        receipt, rows = self.fixture()
        with self.assertRaises(ValueError): checker.validate(receipt, rows[:3])
        rows[3]['sample_id'] = 'a'
        with self.assertRaises(ValueError): checker.validate(receipt, rows)

    def test_invalid_probabilities(self):
        for field, value in [('yes_probability', float('nan')),
                             ('normalized_yes', .9), ('yes_no_mass', .7)]:
            receipt, rows = self.fixture()
            rows[0][field] = value
            with self.assertRaises(ValueError): checker.validate(receipt, rows)

    def test_reasoning_answer_rejected(self):
        receipt, rows = self.fixture()
        rows[0]['answer'] = '<think>Let me inspect'
        with self.assertRaises(ValueError): checker.validate(receipt, rows)

    def test_float_roundoff_not_clipped(self):
        receipt, rows = self.fixture()
        rows[0].update(yes_probability=1., no_probability=3e-11,
                       yes_no_mass=1.00000000003, normalized_yes=1/1.00000000003)
        self.assertTrue(checker.validate(receipt, rows)['numerical_and_format_checks_pass'])
        self.assertGreater(rows[0]['yes_no_mass'], 1.)
        rows[0]['yes_no_mass'] = 1.01
        with self.assertRaises(ValueError): checker.validate(receipt, rows)

    def test_full_development_requires_explicit_size(self):
        receipt, rows = self.fixture()
        template = rows[0]
        receipt['sample_ids'] = [str(i) for i in range(400)]
        rows = [dict(template, sample_id=str(i)) for i in range(400)]
        with self.assertRaises(ValueError): checker.validate(receipt, rows)
        self.assertEqual(checker.validate(receipt, rows, 400)['complete_observations'], 400)
        with self.assertRaises(ValueError): checker.validate(receipt, rows[:399], 400)
