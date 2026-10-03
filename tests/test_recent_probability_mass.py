import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('mass_report',ROOT/'scripts/summarize_recent_vlm_probability_mass.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class MassTests(unittest.TestCase):
    def test_thresholds_are_strict_and_no_exclusion(self):
        receipt = dict(model='synthetic',revision='test',sample_ids=list('abcd'),human_labels_read=False)
        rows = [dict(sample_id=k,yes_probability=m/2,no_probability=m/2,yes_no_mass=m,
                     normalized_yes=.5,answer='Yes',inference_seconds=1.)
                for k,m in zip('abcd',(.05,.1,.5,1.))]
        result = module.summarize(receipt,rows,4)
        self.assertEqual(result['counts'],{'0.1':1,'0.5':2,'0.9':3})
        self.assertEqual(result['median_mass'],.3)
        self.assertEqual(result['rows_excluded'],0)
        self.assertFalse(result['scores_modified'])
