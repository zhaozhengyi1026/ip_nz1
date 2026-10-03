import importlib.util
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('wording_checker',ROOT/'scripts/check_manuscript_wording_numbers.py')
CHECKER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class WordingNumbersTest(unittest.TestCase):
    def setUp(self):
        self.text=(ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8')
        self.inputs=CHECKER.load_inputs()

    def test_real_aggregates(self):
        self.assertEqual(CHECKER.check(self.text,*self.inputs),19)

    def test_recall_tampering(self):
        with self.assertRaises(ValueError):
            CHECKER.check(self.text.replace('8.47% versus7.97%','8.48% versus7.97%'),*self.inputs)

    def test_grid_duplicate(self):
        self.inputs[1]['comparisons'][1]=self.inputs[1]['comparisons'][0]
        with self.assertRaises(ValueError):
            CHECKER.check(self.text,*self.inputs)

    def test_cost_sum_tampering(self):
        self.inputs[2]['incremental_inference_seconds']+=1
        with self.assertRaises(ValueError):
            CHECKER.check(self.text,*self.inputs)

    def test_primary_interval_claim(self):
        c=next(c for c in self.inputs[1]['comparisons'] if c['threshold']==.5 and c['calibration']=='isotonic' and c['scope']=='with_shared_fallback' and c['pool']!='all')
        c['metrics']['error_recall']['ci95_low']=.01
        c['metrics']['error_recall']['ci95_high']=.02
        with self.assertRaises(ValueError):
            CHECKER.check(self.text,*self.inputs)


if __name__=='__main__':
    unittest.main()
