import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from run_sensenova_weighted_canary import json_ready


class LoadingDiagnosticsTest(unittest.TestCase):
    def test_empty_sets(self):
        result=json_ready({'missing_keys':set(),'unexpected_keys':frozenset()})
        self.assertEqual(json.loads(json.dumps(result)),{'missing_keys':[],'unexpected_keys':[]})
    def test_nonempty_keys_not_hidden(self):
        self.assertEqual(json_ready({'missing_keys':{'b','a'}}),{'missing_keys':['a','b']})
    def test_nested(self):
        self.assertEqual(json_ready({'values':({'a','b'},None)}),{'values':[['a','b'],None]})
    def test_unknown_rejected(self):
        with self.assertRaises(TypeError):json_ready(object())


if __name__=='__main__':unittest.main()
