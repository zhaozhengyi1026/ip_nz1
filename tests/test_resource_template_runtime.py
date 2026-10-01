import hashlib
import unittest
from scripts.freeze_resource_template_runtime import FILES
from scripts.verify_resource_template_runtime import verify


class FakeRoot:
    def __init__(self, files):
        self.files = files

    def __truediv__(self, name):
        data = self.files[name]
        class Item:
            def read_bytes(self):
                return data
        return Item()


class ResourceRuntimeTests(unittest.TestCase):
    def receipt(self):
        return {'analysis_status': 'exploratory_post_reveal_resource_template', 'human_labels_read': False,
                'files': {name: hashlib.sha256(b'line\n').hexdigest() for name in FILES},
                'model_revisions': {'Qwen/Qwen3-VL-8B-Instruct': '0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',
                                    'google/gemma-3-12b-it': '96b6f1eccf38110c56df3a15bffe176da04bfd80'}}

    def test_only_newline_equivalence_allowed(self):
        files = {name: b'line\r\n' for name in FILES}
        result = verify(self.receipt(), FakeRoot(files))
        self.assertEqual(result['files_verified'], 10)
        files[FILES[0]] = b'changed\n'
        with self.assertRaises(ValueError):
            verify(self.receipt(), FakeRoot(files))

    def test_incomplete_sources_and_wrong_model_rejected(self):
        files = {name: b'line\n' for name in FILES}
        receipt = self.receipt()
        del receipt['files'][FILES[0]]
        with self.assertRaises(ValueError):
            verify(receipt, FakeRoot(files))
        receipt = self.receipt()
        receipt['model_revisions']['Qwen/Qwen3-VL-8B-Instruct'] = 'other'
        with self.assertRaises(ValueError):
            verify(receipt, FakeRoot(files))
