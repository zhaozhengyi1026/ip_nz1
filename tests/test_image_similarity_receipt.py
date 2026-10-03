"""Verify public screening provenance/coverage, without private image replay."""
import csv
import hashlib
import json
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


class ImageSimilarityReceiptTest(unittest.TestCase):
    def setUp(self):
        self.base=ROOT/'research/artifacts'
        self.receipt=json.loads((self.base/'cross_split_image_dhash_screen_2026-10-03.json').read_text(encoding='utf-8'))

    def test_source_and_implementation_hashes(self):
        for name,expected in self.receipt['source_sha256'].items():
            with self.subTest(source=name):
                self.assertEqual(hashlib.sha256((self.base/name).read_bytes()).hexdigest(),expected)
        self.assertEqual(hashlib.sha256((ROOT/'scripts/screen_cross_split_image_similarity.py').read_bytes()).hexdigest(),self.receipt['implementation_sha256'])

    def test_counts_and_candidate_membership(self):
        memberships={}
        for split,name in [('development','evalmuse_replacement_development_400_manifest.csv'),('test','evalmuse_test_2600_manifest.csv')]:
            with (self.base/name).open(encoding='utf-8',newline='') as handle:
                rows=list(csv.DictReader(handle))
            memberships[split]={r['sample_id'] for r in rows}
            self.assertEqual(len(rows),self.receipt['image_counts'][split])
        self.assertEqual(self.receipt['cross_split_pairs_examined'],len(memberships['development'])*len(memberships['test']))
        pairs=self.receipt['candidate_pairs']
        self.assertEqual(len(pairs),len({(r['development'],r['test']) for r in pairs}))
        for pair in pairs:
            self.assertIn(pair['development'],memberships['development'])
            self.assertIn(pair['test'],memberships['test'])
            self.assertLessEqual(pair['hamming_distance'],self.receipt['hamming_threshold'])
            self.assertGreaterEqual(pair['hamming_distance'],0)

    def test_non_mutating_boundary(self):
        self.assertIs(self.receipt['human_labels_read'],False)
        self.assertIs(self.receipt['split_modified'],False)
        self.assertIn('Candidate screening only',self.receipt['limitation'])


if __name__=='__main__':
    unittest.main()
