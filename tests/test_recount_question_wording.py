import copy
import importlib.util
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('wording_recount',ROOT/'scripts/recount_question_wording.py')
CHECKER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class WordingRecountTest(unittest.TestCase):
    def setUp(self):
        record=dict(prompt_group='g',prompt='two cats',claims=[{'claim_id':'c1'},{'claim_id':'c2'}],
                    questions=[dict(claim_id='c1',question='Are there cats?',expected_answer='Yes'),
                               dict(claim_id='c2',question='Are there two?',expected_answer='Yes')])
        self.source=dict(records=[record],failures=[dict(prompt_group='f',error='schema')])
        self.output=copy.deepcopy(self.source)
        self.output['records'][0]['questions'][1]['question']='Are two cats visible?'

    def test_recount(self):
        result=CHECKER.recount(self.source,self.output)
        self.assertEqual((result['questions'],result['identical_question_texts'],result['identical_percent']),(2,1,50))

    def test_missing_question_rejected(self):
        self.output['records'][0]['questions'].pop()
        with self.assertRaises(ValueError):
            CHECKER.recount(self.source,self.output)

    def test_duplicate_question_rejected(self):
        self.output['records'][0]['questions'][1]=self.output['records'][0]['questions'][0]
        with self.assertRaises(ValueError):
            CHECKER.recount(self.source,self.output)

    def test_order_change_rejected(self):
        self.output['records'][0]['questions'].reverse()
        with self.assertRaises(ValueError):
            CHECKER.recount(self.source,self.output)

    def test_expected_answer_change_rejected(self):
        self.output['records'][0]['questions'][0]['expected_answer']='No'
        with self.assertRaises(ValueError):
            CHECKER.recount(self.source,self.output)


if __name__=='__main__':
    unittest.main()
