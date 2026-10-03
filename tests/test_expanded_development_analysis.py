"""CPU end-to-end analysis tests with synthetic labels only."""
import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class DevelopmentAnalysisTests(unittest.TestCase):
    def setUp(self):
        (ROOT / 'Temp').mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=ROOT / 'Temp')
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        artifacts = self.work / 'research/artifacts'
        artifacts.mkdir(parents=True)
        self.manifest = artifacts / 'evalmuse_replacement_development_400_manifest.csv'
        ids = [f'{i:020d}' for i in range(400)]
        with self.manifest.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(['sample_id', 'prompt'])
            writer.writerows((k, 'synthetic prompt') for k in ids)
        labels = artifacts / 'evalmuse_replacement_development_400_hidden_labels.csv'
        with labels.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(['sample_id', 'human_score_01'])
            writer.writerows((k, .2 + .5*i/400) for i,k in enumerate(ids))
        self.run = self.work / 'run'
        self.run.mkdir()
        receipt = dict(sample_ids=ids, human_labels_read=False, model='synthetic', revision='test',
                       manifest_sha256=hashlib.sha256(self.manifest.read_bytes()).hexdigest())
        (self.run / 'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
        rows = [dict(sample_id=k, normalized_yes=i/400, yes_probability=i/400,
                     no_probability=1-i/400, yes_no_mass=1., answer='Yes', inference_seconds=1.)
                for i,k in enumerate(ids)]
        (self.run / 'scores.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows), encoding='utf-8')
        self.output = self.work / 'analysis.json'

    def execute(self, *extra):
        return subprocess.run([sys.executable, str(ROOT / 'scripts/analyze_expanded_vlm_development.py'),
            '--run', str(self.run), '--output', str(self.output), *extra], cwd=self.work,
            capture_output=True, text=True)

    def test_complete_synthetic_analysis_and_no_overwrite(self):
        result = self.execute()
        self.assertEqual(result.returncode, 0, result.stderr)
        report = json.loads(self.output.read_text())
        self.assertEqual(set(report['calibration']['candidates']), {'identity', 'logistic', 'isotonic'})
        self.assertFalse(report['test_labels_read'])
        before = self.output.read_bytes()
        self.assertNotEqual(self.execute().returncode, 0)
        self.assertEqual(before, self.output.read_bytes())

    def test_manifest_mismatch_is_rejected(self):
        self.manifest.write_text(self.manifest.read_text().replace('synthetic prompt', 'changed'), encoding='utf-8')
        result = self.execute()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('manifest mismatch', result.stderr)
        self.assertFalse(self.output.exists())

    def test_remote_semantic_difference_is_rejected(self):
        remote = self.work / 'remote.csv'
        remote.write_text(self.manifest.read_text().replace('synthetic prompt', 'different'), encoding='utf-8')
        result = self.execute('--manifest', str(remote))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('content differs', result.stderr)

    def test_label_identity_mismatch_is_rejected(self):
        labels = self.work / 'research/artifacts/evalmuse_replacement_development_400_hidden_labels.csv'
        text = labels.read_text(encoding='utf-8')
        labels.write_text(text.replace('00000000000000000000', 'unmatched'), encoding='utf-8')
        result = self.execute()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('label membership mismatch', result.stderr)
        self.assertFalse(self.output.exists())


if __name__ == '__main__':
    unittest.main()
