"""Synthetic selector conversion checks; no human labels or GPU inputs."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from diagnose_genai_selector_versions import versions
from select_for_audit import select


class SelectorDiagnosticTest(unittest.TestCase):
    def rows(self, failed=4):
        return [dict(sample_id=f'{i:03d}', atomic_failure='true' if i < failed else 'false',
                     disagreement=str(i / 20), discrepancy='' if i < failed else str((20-i)/20),
                     L=str(i/20 if i < failed else (20-i)/20)) for i in range(20)]

    def test_original_lists_exactly_match_frozen_function(self):
        rows = self.rows()
        for budget in (1, 5, 10, 20):
            chosen, failed = versions(rows, budget)
            for name, method in [('original_D', 'disagreement'), ('original_L', 'discrepancy'),
                                 ('original_combined_rank', 'combined')]:
                expected = select(rows, method, budget, 6910, .25)
                self.assertEqual(chosen[name], [r['sample_id'] for r in expected])
                self.assertEqual(failed, [r['sample_id'] for r in expected
                                          if r['selection_stratum'] == 'atomic_failure'])
            self.assertEqual(chosen['stratified_raw'][-len(failed):] if failed else [], failed)
            for ids in chosen.values():
                self.assertEqual(len(ids), budget)
                self.assertEqual(len(set(ids)), budget)

    def test_missingness_extremes_and_tied_global_scores(self):
        for failure_count in (0, 20):
            rows = self.rows(failure_count)
            for row in rows:
                row['disagreement'] = row['L'] = '0.5'
                if row['atomic_failure'] == 'false': row['discrepancy'] = '0.5'
            chosen, failed = versions(rows, 5)
            self.assertEqual(len(failed), 5 if failure_count else 0)
            self.assertEqual(chosen['global_raw'], ['000', '001', '002', '003', '004'])
            self.assertEqual(chosen['global_D'], chosen['global_raw'])

    def test_invalid_budget_is_rejected(self):
        for budget in (0, 21):
            with self.assertRaises(ValueError): versions(self.rows(), budget)


if __name__ == '__main__': unittest.main()
