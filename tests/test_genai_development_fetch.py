import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from fetch_genai_development_images import checked_member, verify_image


class DevelopmentFetchTest(unittest.TestCase):
    def test_frozen_member_identity(self):
        row = dict(img_path='DALLE_3/00002.jpeg', generator='DALLE_3', prompt_group='00002')
        self.assertEqual(checked_member(row).as_posix(), row['img_path'])
        for member in ('../00002.jpeg', '/00002.jpeg', 'DALLE_3/00003.jpeg', 'DALLE_3\\00002.jpeg'):
            with self.subTest(member=member), self.assertRaises(ValueError):
                checked_member({**row, 'img_path': member})

    def test_invalid_image_rejected(self):
        with self.assertRaises(Exception):
            verify_image(b'not an image')


if __name__ == '__main__':
    unittest.main()
