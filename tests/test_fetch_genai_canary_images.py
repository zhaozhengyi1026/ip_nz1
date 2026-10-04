import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from fetch_genai_canary_images import RangeFile


class Response:
    def __init__(self, status=206, etag='fixed'):
        self.status=status
        self.headers={'Content-Range':'bytes 0-2/10', 'ETag':etag}
    def __enter__(self): return self
    def __exit__(self,*args): return False
    def read(self, count): return b'abc'


class RangeTests(unittest.TestCase):
    def reader(self):
        reader=RangeFile.__new__(RangeFile)
        reader.url='https://example.com/archive'
        reader.position=reader.transferred=0
        reader.size=10;reader.etag='fixed'
        return reader
    def test_checked_range(self):
        reader=self.reader()
        with patch('urllib.request.urlopen',return_value=Response()):
            self.assertEqual(reader.read(3),b'abc')
        self.assertEqual(reader.tell(),3)
        self.assertEqual(reader.transferred,3)
    def test_full_archive_response_rejected(self):
        with patch('urllib.request.urlopen',return_value=Response(status=200)):
            with self.assertRaises(ValueError): self.reader().read(3)
    def test_changed_archive_rejected(self):
        with patch('urllib.request.urlopen',return_value=Response(etag='changed')):
            with self.assertRaises(ValueError): self.reader().read(3)
