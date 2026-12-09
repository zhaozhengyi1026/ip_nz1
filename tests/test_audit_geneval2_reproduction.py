import unittest
from scripts.audit_geneval2_reproduction import answers, inspect_data, select_panel, synthetic_checks, normalized_text


class GenEval2AuditTests(unittest.TestCase):
    def rows(self):
        return [dict(prompt=f'{level}-{i}', atom_count=level, vqa_list=[['Is it red?', 'Yes']], skills=['attribute'])
                for level in range(3, 11) for i in range(10)]

    def test_count_aliases(self):
        self.assertEqual(answers('How many cats?', 'two'), ['two', 'Two', ' two', ' Two', '2', ' 2'])

    def test_non_count_aliases(self):
        self.assertEqual(answers('Is it red?', 'Yes'), ['Yes', 'yes', ' yes', ' Yes'])

    def test_panel_stable_and_balanced(self):
        rows = self.rows()
        panel = select_panel(rows)
        self.assertEqual(panel, select_panel(rows))
        self.assertEqual(len(panel), 64)
        self.assertEqual(len({r['prompt_id'] for r in panel}), 64)
        self.assertTrue(all(sum(r['atom_count'] == level for r in panel) == 8 for level in range(3, 11)))
        for row in panel:
            self.assertEqual(rows[row['source_row_index_0based']]['prompt'], row['prompt'])

    def test_duplicate_prompts_rejected(self):
        rows = self.rows()
        with self.assertRaises(ValueError):
            inspect_data(rows+[rows[0]])

    def test_skill_mismatch_rejected(self):
        rows = self.rows()
        rows[0]['skills'] = []
        with self.assertRaises(ValueError):
            inspect_data(rows)

    def test_invalid_panel_size(self):
        with self.assertRaises(ValueError):
            select_panel(self.rows(), 0)

    def test_newline_normalization_not_content_changes(self):
        self.assertEqual(normalized_text(b'\xef\xbb\xbfx\r\n'), normalized_text(b'x\n'))
        self.assertNotEqual(normalized_text(b'x\n'), normalized_text(b'y\n'))

    def test_selected_functions_execute_without_module_imports(self):
        source = '''
raise RuntimeError("module must never execute")
def return_numeric_string(number):
    return {"one": "1"}.get(number, "other")
def tifa(vqa_list, image_filepath):
    pred, prob = send_message_with_image("unused", image_filepath)
    score = float(pred.lower() in ["Yes", "yes", " yes", " Yes"])
    return score, [score]
def vqa_score(prompt, image_filepath):
    return ('Does it show "{}"?'.format(prompt)).format(prompt)
'''
        result = synthetic_checks(source)
        self.assertEqual(result['hard_tifa_Yes'], 1.0)
        self.assertEqual(result['vqascore_braces_second_format_error'], 'KeyError')

    def test_ast_missing_function_rejected(self):
        with self.assertRaises(ValueError):
            synthetic_checks('raise RuntimeError("must not execute module")')


if __name__ == '__main__':
    unittest.main()
