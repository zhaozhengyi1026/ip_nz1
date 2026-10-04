import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from check_manuscript_matched_resource_numbers import check


class ProseTest(unittest.TestCase):
    def inputs(self):
        root=ROOT/'research/artifacts'
        load=lambda name:json.loads((root/name).read_text())
        return ((ROOT/'research/manuscript_v0.md').read_text(encoding='utf-8'),
            load('matched_resource_performance_2026-10-04.json'),load('matched_acquisition_full_check_2026-10-04.json'),
            load('matched_resource_independent_check_2026-10-04.json'))

    def test_public_prose(self):self.assertEqual(check(*self.inputs()),14)

    def test_changed_capture_rejected(self):
        text,*inputs=self.inputs()
        with self.assertRaises(ValueError):check(text.replace('finds115','finds116'),*inputs)

    def test_changed_interval_rejected(self):
        text,*inputs=self.inputs()
        with self.assertRaises(ValueError):check(text.replace('[0.71,6.93]','[0.72,6.93]'),*inputs)
