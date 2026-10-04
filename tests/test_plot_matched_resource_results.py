import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from plot_matched_resource_results import points


class FigureTest(unittest.TestCase):
    def fixture(self):
        return dict(all_54_cells=[dict(config=f'{b}/{f:g}',pool=p,human_fraction=h,
            contrasts={'combined_atomic minus combined_extra':{'metrics':{'error_recall':dict(
                difference_a_minus_b=.01,ci95_low=-.1,ci95_high=.1)}}})
            for b in ('hot','cold') for f in (.25,.5,1.) for p in ('all','test_seen_generators','test_heldout_generator')
            for h in (.05,.1,.2)])

    def test_complete_grid(self):self.assertEqual(len(points(self.fixture())),54)

    def test_duplicate_rejected(self):
        r=self.fixture();r['all_54_cells'][-1]=r['all_54_cells'][0]
        with self.assertRaises(ValueError):points(r)

    def test_missing_interval_rejected(self):
        r=self.fixture();r['all_54_cells'][0]['contrasts']['combined_atomic minus combined_extra']['metrics']['error_recall']['ci95_low']=None
        with self.assertRaises(ValueError):points(r)
