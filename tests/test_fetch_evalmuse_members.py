import binascii
import shutil
import unittest
from pathlib import Path

from scripts.fetch_evalmuse_members import verified_existing


class FetchEvalMuseMemberTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_fetch_evalmuse_members"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.path = self.temp / "image.png"
        self.payload = b"valid image payload"
        self.entry = {
            "uncompressed_size": len(self.payload),
            "crc32": binascii.crc32(self.payload) & 0xFFFFFFFF,
        }

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_reuses_only_size_and_crc_verified_file(self):
        self.path.write_bytes(self.payload)
        self.assertEqual(verified_existing(self.path, self.entry), self.payload)
        self.path.write_bytes(b"x" * len(self.payload))
        self.assertIsNone(verified_existing(self.path, self.entry))

    def test_missing_file_is_not_reused(self):
        self.assertIsNone(verified_existing(self.path, self.entry))


if __name__ == "__main__":
    unittest.main()
