"""Public checks for every exact-byte input used by sample reconstruction."""
import hashlib
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class SampleSourceBytesTest(unittest.TestCase):
    def test_all_upstream_manifest_bytes(self):
        base=ROOT/'research/artifacts'
        freeze=json.loads((base/'fixed_pipeline_followup_sample_freeze.json').read_text(encoding='utf-8'))
        for name,expected in freeze['source_sha256'].items():
            with self.subTest(source=name):
                self.assertEqual(hashlib.sha256((base/name).read_bytes()).hexdigest(),expected)

    def test_other_frozen_sample_inputs(self):
        base=ROOT/'research/artifacts'
        freeze=json.loads((base/'fixed_pipeline_followup_sample_freeze.json').read_text(encoding='utf-8'))
        for field,path in [('inventory_sha256',base/'unused_prompt_candidate_inventory.json'),
                           ('protocol_sha256',ROOT/'research/fixed_pipeline_followup_protocol_v1.md'),
                           ('manifest_sha256',base/'fixed_pipeline_followup_manifest.csv')]:
            with self.subTest(source=field):
                self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),freeze[field])


if __name__=='__main__':
    unittest.main()
