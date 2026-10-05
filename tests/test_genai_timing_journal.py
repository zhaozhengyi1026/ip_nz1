import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from run_genai_timed_stage import Journal, FatalGPUAttempt


class TimingJournalTest(unittest.TestCase):
    def test_success_preserves_result_and_failure_preserves_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Journal(Path(directory))
            journal.active = {'sample_id': 'synthetic'}
            result = {'input_token_count': 7}
            self.assertIs(journal.wrap(lambda: result, 'calls')(), result)
            error = ValueError('synthetic failure')

            def fail():
                raise error

            with self.assertRaises(ValueError) as caught:
                journal.wrap(fail, 'calls')()
            self.assertIs(caught.exception, error)
            records = [json.loads(line) for line in (Path(directory) / 'calls.jsonl').read_text().splitlines()]
            self.assertEqual([row['status'] for row in records], ['success', 'failure'])
            self.assertTrue(all(row['attempt_seconds'] >= 0 for row in records))

    def test_synchronization_failure_is_retained(self):
        with tempfile.TemporaryDirectory() as directory:
            def bad_sync():
                raise RuntimeError('synthetic CUDA error')

            journal = Journal(Path(directory), bad_sync)
            with self.assertRaises(RuntimeError):
                journal.wrap(lambda: None, 'calls')()
            record = json.loads((Path(directory) / 'calls.jsonl').read_text())
            self.assertEqual(record['status'], 'failure')
            self.assertIn('synchronization_error', record)

    def test_fatal_gpu_not_caught_as_recoverable_exception(self):
        with tempfile.TemporaryDirectory() as directory:
            def fail():
                raise RuntimeError('CUDA out of memory')

            journal = Journal(Path(directory))
            with self.assertRaises(FatalGPUAttempt):
                journal.wrap(fail, 'calls')()
            self.assertEqual(json.loads((Path(directory) / 'calls.jsonl').read_text())['status'], 'failure')

    def test_nested_journals_are_separate_not_additive(self):
        with tempfile.TemporaryDirectory() as directory:
            journal = Journal(Path(directory))
            journal.active = {'prompt_group': 'synthetic-group'}
            call = journal.wrap(lambda: {'input_token_count': 1}, 'calls')
            journal.wrap(lambda: call(), 'groups')()
            group = json.loads((Path(directory) / 'groups.jsonl').read_text())
            self.assertEqual(group['prompt_group'], 'synthetic-group')
            self.assertGreaterEqual(group['nested_trace_write_seconds'], 0)
