import hashlib
import struct
import tempfile
import unittest
from pathlib import Path
from scripts.check_fresh_t2i_panel import validate
from scripts.freeze_fresh_t2i_prompt_panel import build_panel


class FreshPanelOutputTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = tempfile.TemporaryDirectory(dir=root/'Temp')
        self.addCleanup(self.temp.cleanup)
        self.run = Path(self.temp.name)
        self.panel = build_panel()
        self.receipt = dict(**self.panel['models']['flux2'],human_labels_available=False,prompt_rewriting=False)
        # Header-only fixture deliberately does not certify full PNG decoding.
        self.raw = b'\x89PNG\r\n\x1a\n'+struct.pack('>I',13)+b'IHDR'+struct.pack('>II',1024,1024)
        self.rows = []
        for prompt in self.panel['prompts']:
            for seed in self.panel['seeds']:
                name = f"{prompt['prompt_id']}-{seed}.png"
                (self.run/name).write_bytes(self.raw)
                self.rows.append(dict(**prompt,seed=seed,success=True,attempt_seconds=1.,
                    image_file=name,image_sha256=hashlib.sha256(self.raw).hexdigest(),image_size=[1024,1024]))

    def test_complete_grid_has_no_quality_certificate(self):
        result = validate(self.panel,self.receipt,self.rows,self.run)
        self.assertEqual(result['successful_images'],24)
        self.assertFalse(result['visual_quality_certified'])

    def test_missing_and_duplicate_rows_rejected(self):
        for rows in (self.rows[:-1],self.rows[:-1]+[self.rows[0]]):
            with self.assertRaises(ValueError): validate(self.panel,self.receipt,rows,self.run)

    def test_changed_prompt_rejected(self):
        self.rows[0]['prompt'] = 'changed'
        with self.assertRaises(ValueError): validate(self.panel,self.receipt,self.rows,self.run)

    def test_image_tampering_rejected(self):
        (self.run/self.rows[0]['image_file']).write_bytes(b'corrupt')
        with self.assertRaises(ValueError): validate(self.panel,self.receipt,self.rows,self.run)

    def test_path_escape_rejected(self):
        self.rows[0]['image_file'] = '../image.png'
        with self.assertRaises(ValueError): validate(self.panel,self.receipt,self.rows,self.run)

    def test_failure_remains_in_denominator(self):
        self.rows[0].update(success=False,error='generation failed')
        result = validate(self.panel,self.receipt,self.rows,self.run)
        self.assertEqual(result['completed_attempts'],24)
        self.assertEqual(result['successful_images'],23)
        self.assertEqual(result['failed_attempts'],1)

    def test_invalid_timing_rejected(self):
        self.rows[0]['attempt_seconds'] = float('nan')
        with self.assertRaises(ValueError): validate(self.panel,self.receipt,self.rows,self.run)

    def test_ming_identity_requires_explicit_channel(self):
        self.receipt.update(self.panel['models']['ming'])
        result = validate(self.panel,self.receipt,self.rows,self.run,model_key='ming')
        self.assertEqual(result['successful_images'],24)
        with self.assertRaises(ValueError): validate(self.panel,self.receipt,self.rows,self.run)

    def test_ming_revision_mismatch_rejected(self):
        self.receipt.update(self.panel['models']['ming'])
        self.receipt['revision'] = 'not the frozen checkpoint'
        with self.assertRaises(ValueError): validate(self.panel,self.receipt,self.rows,self.run,model_key='ming')


if __name__ == '__main__': unittest.main()
