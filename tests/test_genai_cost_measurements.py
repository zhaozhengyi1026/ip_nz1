import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from summarize_genai_cost_pilot import check_times


class CostMeasurementsTest(unittest.TestCase):
    def test_success_and_failure_attempts_accepted(self):
        check_times([dict(status=status, attempt_seconds=1.0, nested_trace_write_seconds=0.01)
                     for status in ('success', 'failure')])

    def test_invalid_attempts_rejected(self):
        for attempt, nested in ((math.nan, 0), (-1, 0), (1, 2)):
            with self.subTest(attempt=attempt), self.assertRaises(ValueError):
                check_times([dict(status='failure', attempt_seconds=attempt, nested_trace_write_seconds=nested)])
