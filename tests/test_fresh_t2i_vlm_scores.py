import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_fresh_t2i_vlm_scores import validate


class FreshScoresTests(unittest.TestCase):
    def setUp(self):
        self.rubric = {'prompts': [{'prompt_id': 'p01', 'criteria': [{'criterion_id': 'p01-c01'}]}]}
        self.rows = [dict(channel=channel, prompt_id='p01', seed=seed, criterion_id='p01-c01',
                         yes_probability=.3, no_probability=.2, yes_no_mass=.5, normalized_yes=.6,
                         inference_seconds=.1, input_tokens=100, output_tokens=1, answer='Yes')
                     for channel in ('flux2', 'ming') for seed in (6910, 6911)]

    def test_low_mass_retained(self):
        self.assertEqual(validate(self.rubric, self.rows)['low_binary_mass_below_09'], 4)

    def test_missing_duplicate_and_corrupt_math_rejected(self):
        for rows in (self.rows[:-1], self.rows + [self.rows[0]]):
            with self.assertRaises(ValueError): validate(self.rubric, rows)
        rows = copy.deepcopy(self.rows)
        rows[0]['normalized_yes'] = .8
        with self.assertRaises(ValueError): validate(self.rubric, rows)

    def test_malformed_answer_retained(self):
        self.rows[0]['answer'] = 'I cannot tell'
        self.assertEqual(validate(self.rubric, self.rows)['non_binary_answers'], 1)

    def test_zero_mass_remains_undefined(self):
        self.rows[0].update(yes_probability=0, no_probability=0, yes_no_mass=0, normalized_yes=None)
        self.assertEqual(validate(self.rubric, self.rows)['observations'], 4)


if __name__ == '__main__': unittest.main()
