import copy
import unittest
import test_question_generation_channel as channel_tests
from scripts.calibrate_reworded_atomic import fit, apply


class RewordedCalibrationTests(unittest.TestCase):
    def fixture(self):
        scoring, questions = channel_tests.QuestionChannelTests().fixture()
        rows = [dict(sample_id=f's{i}', atomic_mean_raw=i/399,
                     questions=[dict(yes_no_total_probability_mass=1., generated_text='Yes')])
                for i in range(400)]
        rows[-1].update(questions=[], atomic_mean_raw=None)
        scoring.update(results=rows, failures=[])
        manifest = [dict(sample_id=r['sample_id']) for r in rows]
        labels = [dict(sample_id=r['sample_id'], human_score_01=.5) for r in rows]
        return scoring, questions, manifest, labels

    def test_fit_and_preserve_missing(self):
        scoring, questions, manifest, labels = self.fixture()
        receipt = fit(scoring, questions, manifest, labels)
        self.assertEqual(receipt['fit_rows'], 399)
        self.assertEqual(receipt['unavailable_rows'], 1)
        rows = apply(scoring, questions, receipt)
        self.assertEqual(rows[-1]['calibrated_score'], '')
        self.assertFalse(rows[-1]['available'])
        self.assertAlmostEqual(rows[0]['calibrated_score'], .5)

    def test_fit_rejects_wrong_development_size(self):
        scoring, questions, manifest, labels = self.fixture()
        with self.assertRaises(ValueError):
            fit(scoring, questions, manifest[:-1], labels[:-1])

    def test_apply_rejects_unbound_map(self):
        scoring, questions, manifest, labels = self.fixture()
        receipt = fit(scoring, questions, manifest, labels)
        receipt.pop('question_generation_channel')
        with self.assertRaises(ValueError):
            apply(scoring, questions, receipt)

    def test_fit_rejects_runtime_failures(self):
        scoring, questions, manifest, labels = self.fixture()
        scoring['failures'] = [{'error': 'runtime'}]
        with self.assertRaises(ValueError):
            fit(scoring, questions, manifest, labels)

    def test_invalid_label_on_unavailable_image_rejected(self):
        scoring, questions, manifest, labels = self.fixture()
        labels[-1]['human_score_01'] = float('nan')
        with self.assertRaises(ValueError):
            fit(scoring, questions, manifest, labels)

    def test_apply_rejects_duplicate_ids(self):
        scoring, questions, manifest, labels = self.fixture()
        receipt = fit(scoring, questions, manifest, labels)
        scoring['results'][1]['sample_id'] = scoring['results'][0]['sample_id']
        with self.assertRaises(ValueError):
            apply(scoring, questions, receipt)

    def test_apply_rejects_nonfinite_available_score(self):
        scoring, questions, manifest, labels = self.fixture()
        receipt = fit(scoring, questions, manifest, labels)
        scoring['results'][0]['atomic_mean_raw'] = float('inf')
        with self.assertRaises(ValueError):
            apply(scoring, questions, receipt)
