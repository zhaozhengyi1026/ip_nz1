import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('design_counts', Path(__file__).resolve().parents[1]/'scripts/check_followup_design_counts.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class DesignCountsTests(unittest.TestCase):
    def setUp(self):
        self.receipt = dict(eligible_image_rows=4643, eligible_groups=363,
                            eligible_components=362, selected_seen=2500,
                            selected_heldout=100, selected_total=2600,
                            reserved_seen_pairs=100)
        self.text = '4,643 eligible images in 363 prompt groups and 362 lexical components; 2,500 seen-generator and all 100 eligible Dreamina'

    def test_valid(self):
        self.assertEqual(module.check(self.receipt, self.text), 3)

    def test_wrong_prose(self):
        with self.assertRaises(ValueError):
            module.check(self.receipt, self.text.replace('363', '364'))

    def test_wrong_total(self):
        with self.assertRaises(ValueError):
            module.check(dict(self.receipt, selected_total=2601), self.text)

    def test_wrong_pair_count(self):
        with self.assertRaises(ValueError):
            module.check(dict(self.receipt, reserved_seen_pairs=99), self.text)
