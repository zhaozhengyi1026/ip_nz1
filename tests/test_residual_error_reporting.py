import importlib.util
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('residual_checker',ROOT/'scripts/check_residual_error_reporting.py')
CHECKER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class ResidualReportingTest(unittest.TestCase):
    def setUp(self):
        self.inputs=CHECKER.load_inputs()

    def test_real_reports(self):
        self.assertEqual(CHECKER.check(*self.inputs),9)

    def test_original_report_tampering(self):
        self.inputs[1]=self.inputs[1].replace('0.1947','0.1948')
        with self.assertRaises(ValueError):
            CHECKER.check(*self.inputs)

    def test_followup_report_tampering(self):
        self.inputs[2]=self.inputs[2].replace('0.1812','0.1813')
        with self.assertRaises(ValueError):
            CHECKER.check(*self.inputs)

    def test_residual_arithmetic_tampering(self):
        next(r for r in self.inputs[4] if r['pool']=='all' and r['fraction']=='0.1' and r['method']=='combined')['unselected_mean_error']='0.5'
        with self.assertRaises(ValueError):
            CHECKER.check(*self.inputs)


if __name__=='__main__':
    unittest.main()
