import importlib.util
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('fresh_ui', ROOT/'scripts/build_fresh_t2i_review_ui.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FreshReviewUITests(unittest.TestCase):
    def test_translations_cover_frozen_rubric(self):
        rubric = json.loads((ROOT/'research/artifacts/fresh_t2i_rubric_2026-10-04.json').read_text(encoding='utf-8'))
        self.assertEqual(set(module.ENGLISH), {p['prompt_id'] for p in rubric['prompts']})
        self.assertEqual(sum(map(len,module.ENGLISH.values())),84)
        for p in rubric['prompts']:
            self.assertEqual(len(module.ENGLISH[p['prompt_id']]),len(p['criteria']))
            self.assertTrue(all(text.strip() for text in module.ENGLISH[p['prompt_id']]))

    def test_no_machine_or_identity_inputs(self):
        source = (ROOT/'scripts/build_fresh_t2i_review_ui.py').read_text(encoding='utf-8')
        self.assertNotIn('PRIVATE_identity_map.csv',source)
        self.assertNotIn('scores.jsonl',source)
        template = (ROOT/'scripts/templates/fresh_t2i_review.html').read_text(encoding='utf-8')
        self.assertIn('localStorage.setItem(KEY',template)
        self.assertIn('rubric_sha256',template)
        self.assertIn("state.answers[c.image_id+'/'+q.criterion_id]||''",template)


if __name__ == '__main__': unittest.main()
