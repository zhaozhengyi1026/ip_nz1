import csv
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class RecentSelectionTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(dir=ROOT/'Temp')
        self.addCleanup(self.temp.cleanup)
        self.work = Path(self.temp.name)
        self.manifest = self.work/'manifest.csv'
        ids = [f'{i:05d}' for i in range(2600)]
        with self.manifest.open('w', encoding='utf-8', newline='') as handle:
            writer = csv.writer(handle)
            writer.writerow(['sample_id', 'experiment_pool'])
            writer.writerows((k, 'seen' if i<2000 else 'heldout') for i,k in enumerate(ids))
        manifest_hash = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        self.runs = {}
        definitions = {}
        for name in ('qwen38', 'gemma4'):
            run = self.work/name
            run.mkdir()
            self.runs[name] = run
            receipt = dict(sample_ids=ids, human_labels_read=False, model=name, revision='pinned',
                           source_sha256='source', manifest_sha256=manifest_hash)
            (run/'receipt.json').write_text(json.dumps(receipt), encoding='utf-8')
            rows = [dict(sample_id=k, normalized_yes=.5, yes_probability=.5,
                         no_probability=.5, yes_no_mass=1., answer='Yes', inference_seconds=1.) for k in ids]
            (run/'scores.jsonl').write_text(''.join(json.dumps(r)+'\n' for r in rows), encoding='utf-8')
            definitions[name] = dict(model=name, revision='pinned',
                calibrator={'method': 'logistic', 'intercept': 0., 'slope': 1.})
        self.freeze = self.work/'freeze.json'
        self.freeze.write_text(json.dumps({'models': definitions, 'sources': {
            'scripts/run_expanded_vlm_canary.py': 'source',
            'research/artifacts/evalmuse_test_2600_manifest.csv': manifest_hash}}), encoding='utf-8')
        self.output = self.work/'selections.json'

    def execute(self):
        return subprocess.run([sys.executable, str(ROOT/'scripts/freeze_recent_vlm_test_selections.py'),
            '--qwen', str(self.runs['qwen38']), '--gemma', str(self.runs['gemma4']),
            '--manifest', str(self.manifest), '--freeze', str(self.freeze), '--output', str(self.output)],
            capture_output=True, text=True)

    def test_grid_budget_ties_and_no_overwrite(self):
        result = self.execute()
        self.assertEqual(result.returncode, 0, result.stderr)
        receipt = json.loads(self.output.read_text())
        self.assertFalse(receipt['human_labels_read'])
        self.assertEqual(len(receipt['selections']), 9)
        for cell in receipt['selections']:
            self.assertEqual(len(cell['sample_ids']), cell['budget'])
            self.assertEqual(cell['sample_ids'], sorted(cell['sample_ids']))
            size = {'all':2600, 'seen':2000, 'heldout':600}[cell['pool']]
            self.assertEqual(cell['budget'], int(size*cell['fraction']+.5))
        self.assertNotEqual(self.execute().returncode, 0)

    def test_revision_mismatch_rejected(self):
        path = self.runs['qwen38']/'receipt.json'
        receipt = json.loads(path.read_text())
        receipt['revision'] = 'different'
        path.write_text(json.dumps(receipt), encoding='utf-8')
        result = self.execute()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('model identity mismatch', result.stderr)
        self.assertFalse(self.output.exists())

    def test_incomplete_scores_rejected(self):
        path = self.runs['gemma4']/'scores.jsonl'
        lines = path.read_text().splitlines()
        path.write_text('\n'.join(lines[:-1])+'\n', encoding='utf-8')
        result = self.execute()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('missing, duplicate', result.stderr)
        self.assertFalse(self.output.exists())
