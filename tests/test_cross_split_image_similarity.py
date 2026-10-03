import importlib.util
import sys
import unittest
from pathlib import Path
from PIL import Image

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('similarity_screen',ROOT/'scripts/screen_cross_split_image_similarity.py')
CHECKER=importlib.util.module_from_spec(SPEC)
sys.path.insert(0,str(ROOT/'scripts'))
try:
    SPEC.loader.exec_module(CHECKER)
finally:
    sys.path.pop(0)


class ImageSimilarityScreenTest(unittest.TestCase):
    def test_opposing_horizontal_gradients(self):
        ascending=Image.new('L',(9,8))
        ascending.putdata([x*28 for y in range(8) for x in range(9)])
        descending=Image.new('L',(9,8))
        descending.putdata([(8-x)*28 for y in range(8) for x in range(9)])
        self.assertEqual(CHECKER.dhash(ascending),0)
        self.assertEqual(CHECKER.dhash(descending),(1<<64)-1)

    def test_uniform_images_collide(self):
        self.assertEqual(CHECKER.dhash(Image.new('L',(20,20),0)),CHECKER.dhash(Image.new('L',(20,20),255)))

    def test_inclusive_candidate_threshold(self):
        a=[dict(sample_id='a',hash=0)]
        b=[dict(sample_id='b',hash=15),dict(sample_id='c',hash=31)]
        self.assertEqual(CHECKER.candidates(a,b,4),[dict(development='a',test='b',hamming_distance=4)])


if __name__=='__main__':
    unittest.main()
