"""Synthetic prompt selection tests only, no image/score/human evidence."""
import unittest
from scripts.freeze_original_geneval_drift import choose, CATEGORIES


class DriftSelectionTests(unittest.TestCase):
    def panel(self):
        return [{'tag':c,'prompt':f'synthetic {c} prompt {i}'} for c in CATEGORIES for i in range(7)]

    def test_stratified_deterministic_and_nested_bridge(self):
        panel=self.panel()
        ids=[str(i) for i in range(len(panel))]
        chosen=choose(panel,ids)
        self.assertEqual(chosen,choose(panel,list(reversed(ids))))
        self.assertEqual(len(chosen),24)
        self.assertEqual(sum(row['bridge_subset'] for row in chosen),6)
        for category in CATEGORIES:
            self.assertEqual(sum(row['category']==category for row in chosen),4)
        self.assertTrue(all(row['seed_for_new_generation']==6910+row['source_row_index_0based'] for row in chosen))

    def test_insufficient_category_or_bad_id_not_silently_replaced(self):
        for ids in [['0'],['-1'],['9999']]:
            with self.assertRaises(ValueError):
                choose(self.panel(),ids)

    def test_bad_budget_rejected(self):
        for value in [0,-1,True]:
            with self.assertRaises(ValueError):
                choose(self.panel(),[],value)


if __name__=='__main__':
    unittest.main()
