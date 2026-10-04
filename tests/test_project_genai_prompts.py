import sys
import unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from project_genai_prompts import project


class ProjectionTests(unittest.TestCase):
    def test_embedded_delimiters_and_ratings_not_projected(self):
        rows = project('{"1":{"models":{"m":[1,2,3]},"prompt":"cat, } \\"yes\\""}}')
        self.assertEqual(rows, [{'prompt_group':'1','prompt':'cat, } "yes"'}])

    def test_duplicate_rejected(self):
        with self.assertRaises(ValueError):
            project('{"1":{"prompt":"cat"},"1":{"prompt":"dog"}}')

    def test_missing_prompt_rejected(self):
        with self.assertRaises(ValueError):
            project('{"1":{"models":{"m":[1,2,3]}}}')
