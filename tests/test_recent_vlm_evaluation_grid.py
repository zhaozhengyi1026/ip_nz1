import importlib.util
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
spec = importlib.util.spec_from_file_location('recent_eval', ROOT/'scripts/evaluate_recent_vlm_test_selections.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class GridTests(unittest.TestCase):
    def fixture(self):
        manifest = {str(i): {'experiment_pool': 'test_seen_generators' if i<2000
                            else 'test_heldout_generator'} for i in range(2600)}
        cells = []
        for pool in ('all', 'test_seen_generators', 'test_heldout_generator'):
            ids = [k for k,row in manifest.items() if pool == 'all' or row['experiment_pool'] == pool]
            for fraction in (.05,.10,.20):
                budget = int(len(ids)*fraction+.5)
                cells.append(dict(pool=pool, fraction=fraction, budget=budget, sample_ids=ids[:budget]))
        return dict(human_labels_read=False, selections=cells), manifest

    def test_complete(self): module.validate_selection_grid(*self.fixture())

    def test_duplicate_cell(self):
        receipt, manifest = self.fixture()
        receipt['selections'][-1] = receipt['selections'][0]
        with self.assertRaises(ValueError): module.validate_selection_grid(receipt,manifest)

    def test_duplicate_ids(self):
        receipt, manifest = self.fixture()
        receipt['selections'][0]['sample_ids'][1] = receipt['selections'][0]['sample_ids'][0]
        with self.assertRaises(ValueError): module.validate_selection_grid(receipt,manifest)

    def test_wrong_pool(self):
        receipt, manifest = self.fixture()
        receipt['selections'][-1]['sample_ids'][0] = '0'
        with self.assertRaises(ValueError): module.validate_selection_grid(receipt,manifest)
