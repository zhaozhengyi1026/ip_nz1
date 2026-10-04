import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from summarize_extraction_semantic_policy import summarize
import test_check_extraction_robustness_canary as fixtures


class SemanticSummaryTests(unittest.TestCase):
    def setUp(self):
        fixture=fixtures.ExtractionReceiptTests()
        fixture.setUp()
        self.receipt,self.rows,self.generations,self.freeze=fixture.receipt,fixture.rows,fixture.generations,fixture.freeze
        self.freeze['diagnostic_groups_previously_inspected']=4

    def test_all_groups_and_both_subsets_reported(self):
        report=summarize(self.receipt,self.rows,self.generations,self.freeze)
        self.assertEqual(len(report['summaries']),4)
        self.assertEqual(sum(r['attempts'] for r in report['summaries']),16)
        self.assertEqual(len(report['paired_exact_text_differences']),8)
        self.assertFalse(report['semantic_review_complete'])

    def test_failure_remains_in_attempts_and_generation_cost(self):
        self.rows[0].update(success=False,error='synthetic failed stage')
        report=summarize(self.receipt,self.rows,self.generations,self.freeze)
        first=report['summaries'][0]
        self.assertEqual(first['failures'],1)
        self.assertEqual(first['attempts'],4)
        self.assertEqual(first['generation_count_including_failures'],4)
        self.assertEqual(first['generation_seconds_including_failures'],2.)

    def test_incomplete_run_is_not_accepted(self):
        with self.assertRaises(ValueError):summarize(self.receipt,self.rows[:-1],self.generations,self.freeze)


if __name__=='__main__':unittest.main()
