import importlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
with patch.object(sys, 'path', [str(ROOT / 'scripts'), *sys.path]):
    evaluator = importlib.import_module('evaluate_reworded_selections')


class RewordedEvaluationGateTests(unittest.TestCase):
    def test_existing_output_rejected_before_verification_or_labels(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'Temp') as directory:
            existing = Path(directory) / 'exploratory_reworded_metrics.csv'
            existing.touch()
            argv = ['evaluate', '--output-dir', directory]
            with patch.object(sys, 'argv', argv), patch.object(evaluator.subprocess, 'run') as run, \
                    patch.object(evaluator, 'read_unique') as read:
                with self.assertRaises(FileExistsError):
                    evaluator.main()
                run.assert_not_called()
                read.assert_not_called()
            self.assertEqual(existing.read_bytes(), b'')

    def test_failed_selection_verification_blocks_test_labels_and_outputs(self):
        with tempfile.TemporaryDirectory(dir=ROOT / 'Temp') as directory:
            argv = ['evaluate', '--output-dir', directory, '--base', directory]
            error = subprocess.CalledProcessError(1, ['verify'])
            with patch.object(sys, 'argv', argv), \
                    patch.object(evaluator.subprocess, 'run', side_effect=[None, None, error]) as run, \
                    patch.object(evaluator, 'read_unique') as read:
                with self.assertRaises(subprocess.CalledProcessError):
                    evaluator.main()
                self.assertEqual(run.call_count, 3)
                self.assertIn('verify_original_atomic_development_calibration.py', run.call_args_list[0].args[0][1])
                self.assertIn('verify_reworded_development_calibration.py', run.call_args_list[1].args[0][1])
                self.assertIn('verify_reworded_selections.py', run.call_args_list[2].args[0][1])
                read.assert_not_called()
            self.assertEqual(list(Path(directory).iterdir()), [])
