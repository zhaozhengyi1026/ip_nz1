import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from run_matched_resource_acquisition import calls

class CallsTest(unittest.TestCase):
    def test_unavailable(self):self.assertEqual(calls({'atomic_available':False},'atomic'),[])
    def test_expected_no(self):
        row={'atomic_available':True,'questions':[{'id':'a1','question':'Is text absent?','answer':'No'}]}
        self.assertEqual(calls(row,'atomic')[0],dict(question_id='a1',expected_answer='No',text='Answer the following question about the image. Answer Yes or No. Is text absent?'))
    def test_extra_judge_keeps_unavailable(self):
        result=calls({'atomic_available':False,'prompt':'A red cube.'},'extra_judge')
        self.assertEqual(len(result),1);self.assertEqual(result[0]['expected_answer'],'Yes')
        self.assertEqual(result[0]['text'],'Does this image accurately match the following description? Answer only Yes or No. Description: A red cube.')
    def test_unknown_phase(self):
        with self.assertRaises(ValueError):calls({},'unknown')

if __name__=='__main__':unittest.main()
