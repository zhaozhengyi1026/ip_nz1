"""Synthetic CPU tests; artifacts are not real generated images or model weights."""
import hashlib
from datetime import datetime
import io
import json
from pathlib import Path
import sys
import unittest
import uuid
from unittest.mock import patch

from scripts import generate_geneval2_pilot as gen
from scripts.download_geneval2_models import check_file, safe_target, download_file
from scripts.freeze_geneval2_generators import select_file
from scripts.verify_geneval2_generation import verify as verify_generation


class GenEval2GenerationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path('Temp/runs')/datetime.now().strftime('%Y%m%d')/('geneval2-generation-synthetic-tests-'+uuid.uuid4().hex)
        cls.root.mkdir(parents=True)

    def setUp(self):
        self.case = self.root/uuid.uuid4().hex
        self.case.mkdir()
        self.definition = {'model': 'synthetic/not-a-model', 'revision': 'synthetic-revision'}
        self.panel = [dict(prompt_id=f'p{i}', prompt=f'synthetic prompt {i}', source_row_index_0based=i) for i in range(4)]

    def test_file_selection_avoids_duplicate_sdxl_weights(self):
        self.assertTrue(select_file('text_encoder/model.fp16.safetensors', 'sdxl'))
        self.assertFalse(select_file('text_encoder/model.safetensors', 'sdxl'))
        self.assertTrue(select_file('transformer/diffusion_pytorch_model-00001-of-00009.safetensors', 'qwen_image'))
        self.assertFalse(select_file('transformer/model.bin', 'qwen_image'))
        self.assertFalse(select_file('onnx/model.onnx', 'sdxl'))

    def test_git_and_lfs_hashes(self):
        path = self.case/'blob'
        path.write_bytes(b'test')
        self.assertTrue(check_file(path, {'size': 4, 'sha256': hashlib.sha256(b'test').hexdigest()}))
        self.assertTrue(check_file(path, {'size': 4, 'git_blob_sha1': hashlib.sha1(b'blob 4\0test').hexdigest()}))
        self.assertFalse(check_file(path, {'size': 3, 'sha256': 'wrong'}))
        self.assertFalse(check_file(path, {'size': 4, 'sha256': 'wrong'}))

    def test_model_path_escape_rejected(self):
        for name in ('../weights', '/weights', 'a\\weights'):
            with self.assertRaises(ValueError):
                safe_target(self.case, name)

    def test_verified_cache_requires_no_network(self):
        path = self.case/'blob'
        path.write_bytes(b'test')
        entry = {'path': 'blob', 'size': 4, 'sha256': hashlib.sha256(b'test').hexdigest()}
        with patch('urllib.request.urlopen', side_effect=AssertionError('network forbidden')):
            self.assertEqual(download_file('https://unused.invalid', path, entry)['status'], 'verified_cached')

    def test_verified_partial_is_published_without_network(self):
        partial = self.case/'blob.download-existing.part'
        partial.write_bytes(b'test')
        entry = {'path': 'blob', 'size': 4, 'sha256': hashlib.sha256(b'test').hexdigest()}
        with patch('urllib.request.urlopen', side_effect=AssertionError('network forbidden')):
            self.assertEqual(download_file('https://unused.invalid', self.case/'blob', entry)['status'], 'published_verified_partial')
        self.assertTrue(partial.exists())

    def test_changed_completed_cache_rejected(self):
        path = self.case/'blob'
        path.write_bytes(b'bad!')
        with self.assertRaises(ValueError):
            download_file('https://unused.invalid', path, {'path': 'blob', 'size': 4, 'sha256': hashlib.sha256(b'test').hexdigest()})

    def response(self, data, status=200, headers=None):
        value = io.BytesIO(data)
        value.status = status
        value.headers = headers or {}
        return value

    def test_http_range_resume(self):
        (self.case/'blob.download-prefix.part').write_bytes(b'12')
        entry = {'path': 'blob', 'size': 4, 'sha256': hashlib.sha256(b'1234').hexdigest()}
        response = self.response(b'34', 206, {'Content-Range': 'bytes 2-3/4'})
        with patch('urllib.request.urlopen', return_value=response) as request:
            result = download_file('https://unused.invalid', self.case/'blob', entry)
        self.assertEqual(result['resumed_offset'], 2)
        self.assertEqual(request.call_args.args[0].get_header('Range'), 'bytes=2-')
        self.assertEqual((self.case/'blob').read_bytes(), b'1234')

    def test_ignored_range_restarts_without_destroying_prefix(self):
        prefix = self.case/'blob.download-prefix.part'
        prefix.write_bytes(b'12')
        entry = {'path': 'blob', 'size': 4, 'sha256': hashlib.sha256(b'1234').hexdigest()}
        with patch('urllib.request.urlopen', return_value=self.response(b'1234')):
            result = download_file('https://unused.invalid', self.case/'blob', entry)
        self.assertEqual(result['resumed_offset'], 0)
        self.assertEqual(prefix.read_bytes(), b'12')

    def test_incomplete_response_retries_with_saved_prefix(self):
        entry = {'path': 'blob', 'size': 4, 'sha256': hashlib.sha256(b'1234').hexdigest()}
        responses = [self.response(b'12'), self.response(b'34', 206, {'Content-Range': 'bytes 2-3/4'})]
        with patch('urllib.request.urlopen', side_effect=responses):
            result = download_file('https://unused.invalid', self.case/'blob', entry)
        self.assertEqual(result['resumed_offset'], 2)

    def test_oversize_response_never_published(self):
        entry = {'path': 'blob', 'size': 4, 'sha256': hashlib.sha256(b'1234').hexdigest()}
        with patch('urllib.request.urlopen', return_value=self.response(b'12345')):
            with self.assertRaisesRegex(ValueError, 'exceeds frozen size'):
                download_file('https://unused.invalid', self.case/'blob', entry)
        self.assertFalse((self.case/'blob').exists())

    def test_seed_and_ids_stable(self):
        tasks = gen.prepare(self.panel, self.definition, 'sdxl')
        self.assertEqual([r['seed'] for r in tasks], [6910, 6911, 6912, 6913])
        self.assertEqual(tasks[0]['sample_id'], 'sdxl-p0')

    def test_duplicate_or_unsafe_prompt_ids_rejected(self):
        for rows in (self.panel+self.panel[:1], [dict(self.panel[0], prompt_id='../escape')]):
            with self.assertRaises(ValueError):
                gen.prepare(rows, self.definition, 'sdxl')

    def cli(self, *extra):
        panel_path = self.case/'panel.json'
        freeze_path = self.case/'freeze.json'
        if not panel_path.exists():
            panel_path.write_text(json.dumps(self.panel), encoding='utf-8')
            freeze_path.write_text(json.dumps({'panel_sha256': gen.file_hash(panel_path), 'models': {'sdxl': self.definition}}), encoding='utf-8')
            cache = self.case/'cache/sdxl/synthetic-revision'
            cache.mkdir(parents=True)
            (cache/'model_index.json').write_text('{}', encoding='utf-8')
        return ['generate_geneval2_pilot', '--freeze', str(freeze_path), '--panel', str(panel_path),
                '--model-key', 'sdxl', '--cache', str(self.case/'cache'), '--output', str(self.case/'output'), *extra]

    def fake_backend(self):
        class FakeImage:
            def save(self, path, format=None):
                Path(path).write_bytes(b'synthetic fixture, not a PNG')
        class Fake:
            calls = []

            def __init__(self, definition, local):
                self.runtime = {'kind': 'synthetic_test_not_real_inference', 'tuple_roundtrip': (1, 2)}

            def generate(self, task):
                Fake.calls.append(task['prompt_id'])
                return FakeImage(), {'generation_seconds': 0, 'image_size': [1, 1]}
        return Fake

    def test_canary_resume_reuses_images_and_does_not_change_fingerprint(self):
        backend = self.fake_backend()
        with patch.object(sys, 'argv', self.cli('--canary')), patch.object(gen, 'Generator', backend):
            gen.main()
        self.assertEqual(backend.calls, ['p0', 'p3'])
        original_hash = gen.file_hash(self.case/'output/samples/sdxl-p0/image.png')
        with patch.object(sys, 'argv', self.cli('--resume')), patch.object(gen, 'Generator', backend):
            gen.main()
        self.assertEqual(backend.calls, ['p0', 'p3', 'p1', 'p2'])
        self.assertEqual(original_hash, gen.file_hash(self.case/'output/samples/sdxl-p0/image.png'))
        self.assertEqual(len(json.loads((self.case/'output/manifest-4.json').read_text())), 4)
        with patch.object(sys, 'argv', self.cli('--resume')), patch.object(gen, 'Generator', side_effect=AssertionError('already complete')):
            gen.main()

    def test_changed_panel_blocks_resume(self):
        with patch.object(sys, 'argv', self.cli('--canary')), patch.object(gen, 'Generator', self.fake_backend()):
            gen.main()
        (self.case/'panel.json').write_text('[]', encoding='utf-8')
        with patch.object(sys, 'argv', self.cli('--resume')):
            with self.assertRaisesRegex(ValueError, 'panel mismatch'):
                gen.main()

    def test_tampered_image_rejected_before_model(self):
        with patch.object(sys, 'argv', self.cli('--canary')), patch.object(gen, 'Generator', self.fake_backend()):
            gen.main()
        (self.case/'output/samples/sdxl-p0/image.png').write_bytes(b'changed')
        with patch.object(sys, 'argv', self.cli('--resume')), patch.object(gen, 'Generator', side_effect=AssertionError('GPU forbidden')):
            with self.assertRaisesRegex(ValueError, 'integrity mismatch'):
                gen.main()

    def valid_pixel_canary(self, uniform=False):
        from PIL import Image
        self.definition.update(width=2, height=2)
        backend = self.fake_backend()

        def generate(_self, task):
            image = Image.new('RGB', (2, 2), color=(0, 0, 0))
            if not uniform:
                image.putpixel((0, 0), (255, 0, 0))
            return image, {'generation_seconds': 0, 'image_size': [2, 2], 'peak_memory_bytes': 0}
        with patch.object(sys, 'argv', self.cli('--canary')), patch.object(gen, 'Generator', backend), patch.object(backend, 'generate', generate):
            gen.main()
        return (self.case/'output', self.case/'panel.json', self.case/'freeze.json',
                'sdxl', Path(gen.__file__), Path(gen.__file__).with_name('run_geneval2_scores.py'))

    def test_generation_verifier_distinguishes_canary_from_full_completion(self):
        args = self.valid_pixel_canary()
        report = verify_generation(*args)
        self.assertTrue(report['canary_ready_for_expansion'])
        self.assertFalse(report['complete'])
        self.assertEqual(report['completed'], 2)

    def test_uniform_image_requires_inspection_not_silent_expansion(self):
        report = verify_generation(*self.valid_pixel_canary(uniform=True))
        self.assertFalse(report['canary_ready_for_expansion'])
        self.assertEqual(len(report['uniform_images_requiring_inspection']), 2)

    def test_generation_verifier_rejects_manifest_mismatch(self):
        args = self.valid_pixel_canary()
        (self.case/'output/manifest-2.json').write_text('[]', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'manifest alignment'):
            verify_generation(*args)

    def test_only_unordered_default_parameter_names_are_canonicalized(self):
        a = {'scheduler_config': {'_use_default_values': ['beta', 'sigma'], 'timesteps': [1, 2]}}
        b = {'scheduler_config': {'_use_default_values': ['sigma', 'beta'], 'timesteps': [1, 2]}}
        self.assertEqual(gen.runtime_signature(a), gen.runtime_signature(b))
        b['scheduler_config']['timesteps'] = [2, 1]
        self.assertNotEqual(gen.runtime_signature(a), gen.runtime_signature(b))

    def test_changed_scheduler_parameter_is_not_ignored(self):
        self.assertNotEqual(gen.runtime_signature({'scheduler_config': {'beta': .1}}),
                            gen.runtime_signature({'scheduler_config': {'beta': .2}}))


if __name__ == '__main__':
    unittest.main()
