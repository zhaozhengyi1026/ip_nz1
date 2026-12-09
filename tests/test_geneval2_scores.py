"""Synthetic CPU tests only; no generated images or research findings."""
import json
from datetime import datetime
import math
from pathlib import Path
import sys
import unittest
import uuid
from unittest.mock import patch

from scripts import run_geneval2_scores as runner
from scripts.verify_geneval2_run import verify, compare_summary


class GenEval2ScoreTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path('Temp/runs')/datetime.now().strftime('%Y%m%d')/('geneval2-runner-synthetic-tests-'+uuid.uuid4().hex)
        cls.root.mkdir(parents=True, exist_ok=False)

    def setUp(self):
        self.case = self.root/uuid.uuid4().hex
        self.case.mkdir()
        (self.case/'image.bin').write_bytes(b'synthetic fixture, not a generated image')
        self.panel = [dict(prompt_id='p1', prompt='a red cat', atom_count=3,
                           skills=['attribute'], vqa_list=[['Is it red?', 'Yes']])]
        self.manifest = [dict(sample_id='s1', prompt_id='p1', generator='synthetic', image_path='image.bin')]

    def test_tasks_preserve_templates_and_image_hash(self):
        task = runner.make_tasks(self.panel, self.manifest, self.case)[0]
        self.assertEqual(task['queries'][0]['text'], 'Does this image show "a red cat"? Answer the question with Yes or No.')
        self.assertEqual(task['queries'][1]['text'], 'Is it red? Answer in one word.')
        self.assertEqual(task['image_sha256'], runner.file_hash(self.case/'image.bin'))

    def test_duplicate_sample_rejected(self):
        with self.assertRaises(ValueError):
            runner.make_tasks(self.panel, self.manifest*2, self.case)

    def test_duplicate_pair_rejected(self):
        with self.assertRaises(ValueError):
            runner.make_tasks(self.panel, self.manifest+[dict(self.manifest[0], sample_id='s2')], self.case)

    def test_path_escape_rejected(self):
        for name in ('../escape.png', str((self.case/'image.bin').resolve())):
            with self.assertRaises(ValueError):
                runner.make_tasks(self.panel, [dict(self.manifest[0], image_path=name)], self.case)

    def test_missing_image_rejected(self):
        with self.assertRaises(ValueError):
            runner.make_tasks(self.panel, [dict(self.manifest[0], image_path='absent.png')], self.case)

    def test_unknown_prompt_rejected(self):
        with self.assertRaises(ValueError):
            runner.make_tasks(self.panel, [dict(self.manifest[0], prompt_id='absent')], self.case)

    def test_id_escape_rejected(self):
        with self.assertRaises(ValueError):
            runner.make_tasks(self.panel, [dict(self.manifest[0], sample_id='../escape')], self.case)

    def test_duplicate_panel_id_rejected(self):
        with self.assertRaises(ValueError):
            runner.make_tasks(self.panel+[dict(self.panel[0], prompt='another cat')], self.manifest, self.case)

    def test_multitoken_space_is_only_in_official_branch(self):
        score = runner.score_candidates('5', ['five', '5', ' 5'], [[10], [20], [220, 20]], {10: .2, 20: .3, 220: .4})
        self.assertAlmostEqual(score['official_soft'], .9)
        self.assertAlmostEqual(score['single_token_soft'], .5)
        self.assertEqual(score['excluded_multitoken_aliases'], [' 5'])

    def test_official_duplicates_not_silently_fixed(self):
        score = runner.score_candidates('Yes', ['Yes', 'yes'], [[10], [10]], {10: .4})
        self.assertEqual(score['official_soft'], .8)
        self.assertEqual(score['single_token_soft'], .4)

    def test_hard_normalization_separately_named(self):
        score = runner.score_candidates('Yes\n', ['Yes', 'yes'], [[10], [11]], {10: .4, 11: .1})
        self.assertEqual(score['official_hard'], 0)
        self.assertEqual(score['normalized_hard'], 1)

    def test_bad_mass_rejected(self):
        for value in (True, -1, float('nan'), float('inf'), 1.1):
            with self.assertRaises(ValueError):
                runner.score_candidates('Yes', ['Yes'], [[1]], {1: value})

    def test_gm_zero_and_low_prob(self):
        self.assertEqual(runner.aggregate([0, 1]), {'am': .5, 'gm': 0})
        self.assertAlmostEqual(runner.aggregate([.25, 1])['gm'], .5)
        self.assertAlmostEqual(runner.aggregate([1e-300, 1e-300])['gm']/1e-300, 1)

    def test_bad_aggregates(self):
        for scores in ([], [-1], [float('nan')], [True]):
            with self.assertRaises(ValueError):
                runner.aggregate(scores)

    def test_publish_exclusive_and_interrupted_pending_ignored(self):
        path = self.case/'record.json'
        path.with_name('record.json.pending-interrupted').write_text('{', encoding='utf-8')
        runner.publish(path, {'value': 1})
        with self.assertRaises(FileExistsError):
            runner.publish(path, {'value': 2})
        self.assertEqual(json.loads(path.read_text(encoding='utf-8')), {'value': 1})

    def cli(self, *extra):
        panel = self.case/'panel.json'
        manifest = self.case/'manifest.json'
        if not panel.exists():
            panel.write_text(json.dumps(self.panel), encoding='utf-8')
            manifest.write_text(json.dumps(self.manifest), encoding='utf-8')
        return ['run_geneval2_scores', '--panel', str(panel), '--manifest', str(manifest),
                '--image-root', str(self.case), '--output', str(self.case/'output'), *extra]

    def test_check_only_never_constructs_model_or_output(self):
        with patch.object(sys, 'argv', self.cli('--check-only')), patch.object(runner, 'QwenBackend', side_effect=AssertionError('GPU forbidden')):
            runner.main()
        self.assertFalse((self.case/'output').exists())

    def fake_backend(self, fail_after=None):
        class Fake:
            def __init__(self):
                self.environment = {'kind': 'synthetic_test_not_real_inference'}
                self.calls = 0

            def run(self, query, image):
                self.calls += 1
                if fail_after is not None and self.calls > fail_after:
                    raise RuntimeError('synthetic interruption')
                ids = [[i+10] for i in range(len(query['aliases']))]
                masses = {ids[i][0]: .1 for i in range(len(ids))}
                return {'prediction': 'Yes', 'token_ids': ids, 'token_masses': {str(k): v for k, v in masses.items()},
                        'scores': runner.score_candidates('Yes', query['aliases'], ids, masses), 'inference_seconds': 0}
        return Fake

    def test_partial_query_resume_and_no_model_on_completed_resume(self):
        with patch.object(sys, 'argv', self.cli()), patch.object(runner, 'QwenBackend', self.fake_backend(fail_after=1)):
            with self.assertRaisesRegex(RuntimeError, 'synthetic interruption'):
                runner.main()
        self.assertTrue((self.case/'output/s1--holistic.json').exists())
        self.assertFalse((self.case/'output/s1--atom-00.json').exists())
        with patch.object(sys, 'argv', self.cli('--resume')), patch.object(runner, 'QwenBackend', self.fake_backend()):
            runner.main()
        with patch.object(sys, 'argv', self.cli('--resume')), patch.object(runner, 'QwenBackend', side_effect=AssertionError('already completed')):
            runner.main()
        summaries = list((self.case/'output').glob('summary-*.json'))
        self.assertEqual(len(summaries), 2)

    def test_changed_image_rejects_resume_before_gpu(self):
        with patch.object(sys, 'argv', self.cli()), patch.object(runner, 'QwenBackend', self.fake_backend()):
            runner.main()
        (self.case/'image.bin').write_bytes(b'changed')
        with patch.object(sys, 'argv', self.cli('--resume')), patch.object(runner, 'QwenBackend', side_effect=AssertionError('GPU forbidden')):
            with self.assertRaisesRegex(ValueError, 'inputs/code changed'):
                runner.main()

    def test_tampered_checkpoint_rejected(self):
        with patch.object(sys, 'argv', self.cli()), patch.object(runner, 'QwenBackend', self.fake_backend()):
            runner.main()
        path = self.case/'output/s1--holistic.json'
        record = json.loads(path.read_text(encoding='utf-8'))
        record['inference_seconds'] = 123
        # Deliberate mutation confined to synthetic fixture for integrity test.
        path.write_text(json.dumps(record), encoding='utf-8')
        with patch.object(sys, 'argv', self.cli('--resume')):
            with self.assertRaisesRegex(ValueError, 'integrity mismatch'):
                runner.main()

    def test_swapped_image_identity_rejected_even_with_valid_record_hash(self):
        with patch.object(sys, 'argv', self.cli()), patch.object(runner, 'QwenBackend', self.fake_backend()):
            runner.main()
        path = self.case/'output/s1--holistic.json'
        record = json.loads(path.read_text(encoding='utf-8'))
        record['identity']['sample_id'] = 'another-image'
        record['record_hash'] = runner.digest({k: v for k, v in record.items() if k != 'record_hash'})
        path.write_text(json.dumps(record), encoding='utf-8')
        with patch.object(sys, 'argv', self.cli('--resume')):
            with self.assertRaisesRegex(ValueError, 'provenance mismatch'):
                runner.main()

    def test_independent_verifier_accepts_and_detects_tamper(self):
        with patch.object(sys, 'argv', self.cli()), patch.object(runner, 'QwenBackend', self.fake_backend()):
            runner.main()
        # Independent verifier reads manifests and real code hashes, not model mocks.
        source = Path(runner.__file__)
        report = verify(self.case/'output', self.case, source, source.with_name('audit_geneval2_reproduction.py'))
        self.assertTrue(report['passed'])
        self.assertEqual(report['records_with_image_identity'], 2)
        path = next((self.case/'output').glob('summary-*.json'))
        summary = json.loads(path.read_text(encoding='utf-8'))
        summary['images'][0]['official']['am'] = .123
        path.write_text(json.dumps(summary), encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'summary mismatch'):
            verify(self.case/'output', self.case, source, source.with_name('audit_geneval2_reproduction.py'))

    def verified_synthetic_run(self):
        with patch.object(sys, 'argv', self.cli()), patch.object(runner, 'QwenBackend', self.fake_backend()):
            runner.main()
        source = Path(runner.__file__)
        return (self.case/'output', self.case, source, source.with_name('audit_geneval2_reproduction.py'))

    def test_production_manifest_explicit_root_and_panel(self):
        args = self.verified_synthetic_run()
        manifest = self.case/'manifest-1.json'
        manifest.write_bytes((self.case/'manifest.json').read_bytes())
        report = verify(*args, manifest, self.case, self.case/'panel.json')
        self.assertTrue(report['panel_checked'])
        self.assertEqual(report['completed_queries'], 2)

    def test_verifier_rejects_manifest_change(self):
        args = self.verified_synthetic_run()
        (self.case/'manifest.json').write_text(json.dumps(self.manifest*2), encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'manifest hash'):
            verify(*args)

    def test_verifier_rejects_panel_change(self):
        args = self.verified_synthetic_run()
        (self.case/'panel.json').write_text('[]', encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'panel hash'):
            verify(*args, panel_path=self.case/'panel.json')

    def test_verifier_rejects_unsafe_manifest_even_when_config_hashes_match(self):
        args = self.verified_synthetic_run()
        manifest = self.case/'manifest.json'
        values = json.loads(manifest.read_text(encoding='utf-8'))
        values[0]['image_path'] = '../escape.bin'
        manifest.write_text(json.dumps(values), encoding='utf-8')
        run_path = self.case/'output/run.json'
        run = json.loads(run_path.read_text(encoding='utf-8'))
        run['config']['manifest_sha256'] = runner.file_hash(manifest)
        run['fingerprint'] = runner.digest(run['config'])
        run_path.write_text(json.dumps(run), encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'unsafe image path'):
            verify(*args)

    def test_only_positive_gm_cross_platform_roundoff_allowed(self):
        expected = {'images': [{'official': {'gm': .5, 'am': .5}}]}
        actual = {'images': [{'official': {'gm': math.nextafter(.5, 1), 'am': .5}}]}
        differences = compare_summary(actual, expected)
        self.assertEqual(len(differences), 1)
        self.assertEqual(differences[0]['difference_in_ulps'], 1)
        actual['images'][0]['official']['am'] = math.nextafter(.5, 1)
        with self.assertRaisesRegex(AssertionError, 'summary mismatch'):
            compare_summary(actual, expected)

    def test_large_gm_delta_zero_and_nonfinite_are_not_roundoff(self):
        for actual, expected in [(0., 5e-324), (.5+10*math.ulp(.5), .5), (math.nan, .5), (math.inf, .5)]:
            with self.assertRaisesRegex(AssertionError, 'summary mismatch'):
                compare_summary({'images': [{'official': {'gm': actual}}]}, {'images': [{'official': {'gm': expected}}]})

    def test_production_missing_identity_rejected_even_if_record_digest_valid(self):
        args = self.verified_synthetic_run()
        path = self.case/'output/s1--holistic.json'
        value = json.loads(path.read_text(encoding='utf-8'))
        del value['identity']
        value['record_hash'] = runner.digest({k:v for k,v in value.items() if k!='record_hash'})
        path.write_text(json.dumps(value), encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'production image identity'):
            verify(*args, panel_path=self.case/'panel.json')

    def test_production_alias_changes_rejected_even_if_run_digest_valid(self):
        args = self.verified_synthetic_run()
        path = self.case/'output/run.json'
        value = json.loads(path.read_text(encoding='utf-8'))
        value['config']['tasks'][0]['queries'][1]['aliases']=['No']
        value['fingerprint']=runner.digest(value['config'])
        path.write_text(json.dumps(value), encoding='utf-8')
        with self.assertRaisesRegex(AssertionError, 'panel aliases'):
            verify(*args, panel_path=self.case/'panel.json')


if __name__ == '__main__':
    unittest.main()
