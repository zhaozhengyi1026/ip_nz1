import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_genai_canary import commands, QWEN, GEMMA


class CanaryCommandTests(unittest.TestCase):
    def test_pinned_four_stage_pipeline_and_failure_retention(self):
        stages=commands()
        self.assertEqual(len(stages),4)
        for stage,pin in zip(stages,(QWEN,QWEN,GEMMA,QWEN)):
            self.assertEqual(stage[-4:],list(pin))
        self.assertIn('--allow-question-generation-failures',stages[-1])
        self.assertEqual(stages[0][stages[0].index('--output')+1],
                         stages[-1][stages[-1].index('--questions')+1])
        outputs=[stage[stage.index('--output')+1] for stage in stages]
        self.assertEqual(len(set(outputs)),4)

    def test_command_paths_portable(self):
        for command in commands():
            self.assertTrue(all('\\' not in value for value in command))
