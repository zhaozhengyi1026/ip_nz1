import unittest

from scripts.run_extraction_robustness_canary import select_development_groups


class ExtractionDevelopmentSelectionTests(unittest.TestCase):
    def rows(self):
        return [dict(split='replacement_development',prompt_group=f'g{i % 20:02d}',
                     prompt=f'prompt {i % 20}') for i in range(400)]

    def test_selection_is_fixed_and_order_independent(self):
        rows = self.rows()
        result = select_development_groups(rows)
        self.assertEqual(list(result), [f'g{i:02d}' for i in range(8)])
        self.assertEqual(result, select_development_groups(list(reversed(rows))))

    def test_expanded_development_scope_has_distinct_next_eight(self):
        selected=select_development_groups(self.rows(),16)
        self.assertEqual(list(selected),[f'g{i:02d}' for i in range(16)])
        self.assertEqual(list(selected)[:8],list(select_development_groups(self.rows())))

    def test_rejects_test_pool(self):
        rows = self.rows()
        rows[0]['split'] = 'test'
        with self.assertRaises(ValueError): select_development_groups(rows)

    def test_rejects_incomplete_pool(self):
        with self.assertRaises(ValueError): select_development_groups(self.rows()[:-1])

    def test_rejects_conflicting_group_text(self):
        rows = self.rows()
        rows[20]['prompt'] = 'conflicting prompt'
        with self.assertRaises(ValueError): select_development_groups(rows)

    def test_rejects_unavailable_or_invalid_count(self):
        for count in (0, -1, 21):
            with self.assertRaises(ValueError): select_development_groups(self.rows(),count)


if __name__ == '__main__': unittest.main()
