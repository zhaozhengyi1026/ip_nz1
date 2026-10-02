import subprocess
import unittest
from unittest.mock import patch
from scripts.run_followup_question_production import checked


class FollowupExitTests(unittest.TestCase):
    def test_accept_declared_structural_failure_exit(self):
        with patch('scripts.run_followup_question_production.subprocess.run',return_value=subprocess.CompletedProcess(['x'],2)):
            self.assertEqual(checked(['x'],(0,2)),2)

    def test_runtime_failure_is_not_accepted(self):
        with patch('scripts.run_followup_question_production.subprocess.run',return_value=subprocess.CompletedProcess(['x'],1)):
            with self.assertRaises(RuntimeError):
                checked(['x'],(0,2))

    def test_default_validation_requires_success(self):
        with patch('scripts.run_followup_question_production.subprocess.run',return_value=subprocess.CompletedProcess(['x'],2)):
            with self.assertRaises(RuntimeError):
                checked(['x'])
