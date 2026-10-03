import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('review_entropy_checker', ROOT/'scripts/check_manuscript_review_entropy_numbers.py')
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class ReviewEntropyNumbersTest(unittest.TestCase):
    def setUp(self):
        self.text = (ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
        a = ROOT/'research/artifacts'
        self.review = json.loads((a/'evalmuse_test_2600_failure_review_summary.json').read_text(encoding='utf-8'))
        self.entropy = json.loads((a/'exploratory_response_entropy_development_gate.json').read_text(encoding='utf-8'))

    def test_real_aggregates(self):
        self.assertEqual(CHECKER.check(self.text, self.review, self.entropy), 18)

    def test_visible_count_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('39/64 cases', '40/64 cases'), self.review, self.entropy)

    def test_entropy_interval_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('[-2.60,10.41]', '[-2.60,10.42]'), self.review, self.entropy)

    def test_test_label_boundary(self):
        self.entropy['test_labels_read'] = True
        with self.assertRaises(ValueError):
            CHECKER.check(self.text, self.review, self.entropy)


if __name__ == '__main__':
    unittest.main()
