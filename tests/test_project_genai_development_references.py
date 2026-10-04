import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from project_genai_development_references import selected_records


class ProjectionTests(unittest.TestCase):
    def test_reserve_record_never_decoded(self):
        text='{"dev":{"models":{"m":[1,2,3]}},"reserve":{"models":{"m":[4,5,4]}}}'
        decoder=json.JSONDecoder();starts=[]
        class Spy:
            def raw_decode(self,source,pos):
                starts.append(pos)
                return decoder.raw_decode(source,pos)
        with patch('project_genai_development_references.json.JSONDecoder',return_value=Spy()):
            records,skipped=selected_records(text,{'dev'})
        self.assertEqual(set(records),{'dev'})
        self.assertEqual(skipped,1)
        self.assertEqual(len(starts),3)  # two index strings, one development object

    def test_missing_selected_group_rejected(self):
        with self.assertRaises(ValueError):selected_records('{"reserve":{}}',{'dev'})
