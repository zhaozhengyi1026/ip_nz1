import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('uniform',Path(__file__).resolve().parents[1]/'scripts/freeze_uniform_random_supplement.py')
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class UniformTests(unittest.TestCase):
    def rows(self):
        return [dict(sample_id=str(i),experiment_pool='seen' if i<2500 else 'heldout') for i in range(2600)]

    def test_membership_budget_and_order_invariance(self):
        rows=self.rows()
        groups=module.selections(rows)
        self.assertEqual(len(groups),900)
        self.assertEqual(groups,module.selections(list(reversed(rows))))
        for group in groups:
            self.assertEqual(len(set(group['sample_ids'])),group['budget'])
            self.assertTrue(set(group['sample_ids']) <= {r['sample_id'] for r in rows if group['pool']=='all' or r['experiment_pool']==group['pool']})

    def test_reject_labels(self):
        rows=self.rows();rows[0]['human_score_01']='.5'
        with self.assertRaises(ValueError):module.selections(rows)

    def test_reject_duplicates(self):
        rows=self.rows();rows[0]['sample_id']=rows[1]['sample_id']
        with self.assertRaises(ValueError):module.selections(rows)
