import csv
import json
from pathlib import Path
import unittest
from scripts.check_manuscript_followup_numbers import check

ROOT=Path(__file__).resolve().parents[1]


class FollowupManuscriptTests(unittest.TestCase):
    def inputs(self):
        base=ROOT/'research/artifacts'
        with (base/'fixed_pipeline_followup_metrics.csv').open(encoding='utf-8',newline='') as handle:
            rows=list(csv.DictReader(handle))
        return [(ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),rows,
            json.loads((base/'fixed_pipeline_followup_bootstrap.json').read_text(encoding='utf-8')),
            json.loads((base/'fixed_pipeline_followup_production_costs.json').read_text(encoding='utf-8'))]

    def test_current_primary_results(self):
        self.assertEqual(check(*self.inputs()),23)

    def test_wrong_recall_rejected(self):
        args=self.inputs(); args[0]=args[0].replace('combined102 (13.33%)','combined102 (99.99%)')
        with self.assertRaises(ValueError): check(*args)

    def test_wrong_interval_rejected(self):
        args=self.inputs(); args[0]=args[0].replace('[−2.59,2.17]','[−2.59,9.99]')
        with self.assertRaises(ValueError): check(*args)


if __name__=='__main__': unittest.main()
