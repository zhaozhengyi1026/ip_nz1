import sys
import unittest
import csv
import json
from unittest.mock import Mock
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_genai_canary import commands, QWEN, GEMMA, MANIFEST, validate_question_membership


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

    def question_fixture(self):
        with MANIFEST.open(encoding='utf-8',newline='') as handle:
            groups={r['prompt_group']:r for r in csv.DictReader(handle)}
        members=[{'prompt_group':k,'prompt':r['prompt']} for k,r in groups.items()]
        return dict(model_id=QWEN[1],revision=QWEN[-1],records=members[:3],failures=members[3:])

    def test_complete_partial_failure_membership_retained(self):
        path=Mock();path.read_text.return_value=json.dumps(self.question_fixture())
        self.assertEqual(validate_question_membership(path),{'successful_groups':3,'failed_groups':1})

    def test_incomplete_partial_artifact_rejected(self):
        artifact=self.question_fixture();artifact['failures']=[]
        path=Mock();path.read_text.return_value=json.dumps(artifact)
        with self.assertRaises(ValueError):validate_question_membership(path)
