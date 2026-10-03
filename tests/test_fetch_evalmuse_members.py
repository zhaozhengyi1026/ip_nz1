import binascii
import http.client
import shutil
import unittest
from unittest.mock import MagicMock, patch
from pathlib import Path

from scripts.fetch_evalmuse_members import verified_existing, request_bytes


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

    def test_incomplete_response_is_retried_without_accepting_partial_bytes(self):
        response = MagicMock(status=206)
        response.read.side_effect = [http.client.IncompleteRead(b'part',4), b'complete']
        response.__enter__.return_value = response
        with patch('scripts.fetch_evalmuse_members.urllib.request.urlopen', return_value=response) as opener:
            with patch('scripts.fetch_evalmuse_members.time.sleep') as sleep:
                self.assertEqual(request_bytes('https://example.test/data',(0,7)), b'complete')
                self.assertEqual(opener.call_count,2)
                sleep.assert_called_once_with(1)

    def test_incomplete_response_exhaustion_preserves_cause(self):
        response = MagicMock(status=206)
        response.read.side_effect = http.client.IncompleteRead(b'partial',4)
        response.__enter__.return_value = response
        with patch('scripts.fetch_evalmuse_members.urllib.request.urlopen', return_value=response) as opener:
            with patch('scripts.fetch_evalmuse_members.time.sleep') as sleep:
                with self.assertRaisesRegex(RuntimeError,'after 3 attempts') as caught:
                    request_bytes('https://example.test/data',(0,10),retries=3)
                self.assertIsInstance(caught.exception.__cause__,http.client.IncompleteRead)
                self.assertEqual(opener.call_count,3)
                self.assertEqual(sleep.call_count,2)


if __name__ == "__main__":
    unittest.main()
