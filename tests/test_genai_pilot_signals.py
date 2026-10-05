import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from build_genai_pilot_signals import select


class PilotSignalsTest(unittest.TestCase):
    def test_ties_are_identity_sorted(self):
        rows = [dict(sample_id=identity, D=1, L=1, E=1, combined_atomic=1, combined_extra=1)
                for identity in ('z', 'a', 'b')]
        result = select(rows, .5)
        self.assertTrue(all(ids == ['a', 'b'] for ids in result.values()))

    def test_unavailable_rows_remain_eligible(self):
        rows = [dict(sample_id=str(index), atomic_available=False, D=index, L=index, E=index,
                     combined_atomic=index, combined_extra=index) for index in range(10)]
        result = select(rows, .1)
        self.assertTrue(all(ids == ['9'] for ids in result.values()))
