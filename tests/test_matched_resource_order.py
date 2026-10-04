import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from freeze_matched_resource_cohort import ordered,availability


class OrderTest(unittest.TestCase):
    def test_hash_order_independent_of_input(self):
        rows=[{'sample_id':str(i)} for i in range(20)]
        self.assertEqual(ordered(rows),ordered(list(reversed(rows))))
        expected=sorted(rows,key=lambda r:hashlib.sha256(('6910|'+r['sample_id']).encode()).digest())
        self.assertEqual(ordered(rows),expected)
    def test_preserves_rows(self):
        rows=[dict(sample_id='a',failure=True),dict(sample_id='b',failure=False)]
        self.assertEqual({r['sample_id']:r['failure'] for r in ordered(rows)},{'a':True,'b':False})
    def test_duplicates_rejected(self):
        with self.assertRaises(ValueError):ordered([{'sample_id':'a'},{'sample_id':'a'}])
    def test_empty_rejected(self):
        with self.assertRaises(ValueError):ordered([{'sample_id':''}])
    def test_zero_questions_not_available(self):
        self.assertEqual(availability('a',{'a':{}},{},{'a':[]}),
                         (False,'zero_visually_verifiable_questions'))
    def test_failure_distinct(self):
        self.assertEqual(availability('a',{}, {'a':{}},{}),(False,'frozen_question_generation_failure'))
    def test_real_questions_available(self):
        self.assertEqual(availability('a',{'a':{}},{},{'a':[{}]}),(True,None))
    def test_missing_group_rejected(self):
        with self.assertRaises(ValueError):availability('a',{},{},{})


if __name__=='__main__':unittest.main()
