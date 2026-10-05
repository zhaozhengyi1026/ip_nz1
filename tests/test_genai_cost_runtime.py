import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_genai_cost_pilot import commands, validate_output, QWEN


class CostRuntimeTest(unittest.TestCase):
    def test_smoke_and_pilot_are_separate_complete_stage_plans(self):
        for smoke in (False, True):
            plan = commands(smoke)
            self.assertEqual([cmd[cmd.index('--stage') + 1] for cmd in plan],
                             ['generation', 'holistic', 'holistic', 'atomic', 'extra'])
            self.assertTrue(all('canary' in cmd[cmd.index('--manifest') + 1] for cmd in plan) if smoke
                            else all('cost_pilot' in cmd[cmd.index('--manifest') + 1] for cmd in plan))

    def test_wrong_model_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'synthetic.json'
            path.write_text(json.dumps(dict(model_id='wrong', revision=QWEN[1])))
            with self.assertRaises(ValueError):
                validate_output(path, commands()[0], [])

    def test_duplicate_results_rejected(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'synthetic.json'
            path.write_text(json.dumps(dict(model_id=QWEN[0], revision=QWEN[1],
                                            results=[{'sample_id': 'a'}, {'sample_id': 'a'}], failures=[])))
            with self.assertRaises(ValueError):
                validate_output(path, commands()[1], [{'sample_id': 'a'}])
