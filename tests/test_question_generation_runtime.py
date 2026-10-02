import hashlib
import tempfile
import unittest
from pathlib import Path
from scripts.freeze_question_generation_runtime import FILES
from scripts.verify_question_generation_runtime import verify


class QuestionRuntimeTests(unittest.TestCase):
    def test_exact_source_set_and_newline_equivalence(self):
        with tempfile.TemporaryDirectory(dir=Path(__file__).resolve().parents[1]/'Temp') as folder:
            root = Path(folder)
            for name in FILES:
                path = root/name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(b'line\r\n')
            receipt = dict(analysis_status='exploratory_post_reveal_question_generation', human_labels_read=False,
                           model_id='Qwen/Qwen3-VL-8B-Instruct', revision='0c351dd01ed87e9c1b53cbc748cba10e6187ff3b',
                           files={name: hashlib.sha256(b'line\n').hexdigest() for name in FILES})
            self.assertEqual(verify(receipt, root)['files_verified'], 12)
            (root/FILES[0]).write_bytes(b'changed\n')
            with self.assertRaises(ValueError):
                verify(receipt, root)

    def test_missing_source_rejected(self):
        with self.assertRaises(ValueError):
            verify(dict(analysis_status='exploratory_post_reveal_question_generation',
                        human_labels_read=False, files={}), Path('.'))
