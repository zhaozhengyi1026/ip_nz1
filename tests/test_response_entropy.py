import unittest
from scripts.check_development_response_entropy import entropy


class ResponseEntropyTests(unittest.TestCase):
    def test_extremes_and_maximum(self):
        self.assertEqual(entropy(0), 0)
        self.assertEqual(entropy(1), 0)
        self.assertAlmostEqual(entropy(.5), 1)

    def test_symmetric_not_low_score(self):
        self.assertAlmostEqual(entropy(.1), entropy(.9))
        self.assertLess(entropy(.01), entropy(.4))

    def test_invalid_probability_rejected(self):
        for value in (float('nan'), float('inf'), -.1, 1.1, True, '0.5'):
            with self.assertRaises(ValueError):
                entropy(value)
