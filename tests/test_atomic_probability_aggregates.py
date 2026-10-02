import unittest
from scripts.verify_atomic_probability_aggregates import verify


class AtomicProbabilityAggregateTests(unittest.TestCase):
    def fixture(self):
        question = dict(answer='No', normalized_yes_probability=.2,
                        normalized_no_probability=.8, yes_no_total_probability_mass=.95,
                        expected_answer_probability=.8)
        return dict(results=[dict(sample_id='a', questions=[question], atomic_question_count=1,
                                 atomic_mean_raw=.8, atomic_min_raw=.8)])

    def test_no_answer_uses_no_probability(self):
        self.assertEqual(verify(self.fixture())['calls_verified'], 1)

    def test_tampered_expected_answer_or_mean_rejected(self):
        for location in ('question', 'aggregate'):
            data = self.fixture()
            if location == 'question':
                data['results'][0]['questions'][0]['expected_answer_probability'] = .2
            else:
                data['results'][0]['atomic_mean_raw'] = .2
            with self.assertRaises(ValueError):
                verify(data)

    def test_boolean_probability_rejected(self):
        data = self.fixture()
        data['results'][0]['questions'][0]['yes_no_total_probability_mass'] = True
        with self.assertRaises(ValueError):
            verify(data)
