import csv
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from scripts.freeze_followup_selections import freeze, ROOT, sha256
from scripts.evaluate_followup_selections import verify
from scripts.run_followup_visual_pipeline import preflight, verify_question_production, decode_pixels
from PIL import Image
from scripts.freeze_followup_inference_sources import sources, commands
from scripts.verify_followup_rankings import independent_ids
from scripts.select_for_audit import select
from scripts.reveal_followup_labels import reveal


class FollowupPreparationTests(unittest.TestCase):
    def test_pixel_decode_and_corruption_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            Image.new('RGB',(2,2)).save(root/'test.png')
            self.assertEqual(decode_pixels([dict(img_path='test.png')],root),1)
            (root/'test.png').write_bytes(b'corrupted image')
            with self.assertRaises(OSError):
                decode_pixels([dict(img_path='test.png')],root)
    def test_base_questions_cannot_bypass_one_retry_policy(self):
        with self.assertRaisesRegex(ValueError, 'final one-retry'):
            verify_question_production(Path('unused'),Path('questions.json'),[],{}, {})
    def test_reveal_gate_failure_never_opens_vault(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch('scripts.reveal_followup_labels.verify', side_effect=ValueError('freeze gate')):
                with self.assertRaisesRegex(ValueError, 'freeze gate'):
                    reveal(root/'freeze',root/'features',root/'manifest',root/'application',
                        root/'nonexistent-vault',root/'hidden_labels.csv',root/'receipt.json')
            self.assertFalse((root/'hidden_labels.csv').exists())
    def test_independent_ranks_ties_missingness_and_random(self):
        rows = [dict(sample_id=f'{i:03}', atomic_failure=str(i%4==0),
            disagreement=str(i%3), discrepancy=str(i%5), complexity=str(i%2), atomic_risk=str(i%7))
            for i in range(23)]
        for method in ('disagreement','discrepancy','complexity','atomic_only','combined','random'):
            for budget in (1,7,23):
                for seed in (6910,6931):
                    self.assertEqual(independent_ids(rows, method, budget, seed),
                        [r['sample_id'] for r in select(rows,method,budget,seed,.25)])
    def test_existing_output_rejected_before_inputs(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(FileExistsError):
                preflight(Path('absent'), Path('absent'), Path('absent'), Path('absent'), Path(directory))

    def test_source_tampering_rejected_before_questions(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source = root/'freeze.json'
            source.write_text(json.dumps(dict(files={}, commands={})), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'frozen sources'):
                preflight(source, root/'absent', root/'absent', root/'absent', root/'out')

    def test_wrong_question_model_rejected_before_image_reads(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            source, questions = root/'freeze.json', root/'questions.json'
            source.write_text(json.dumps(dict(files=sources(ROOT), commands=commands())), encoding='utf-8')
            questions.write_text(json.dumps(dict(model_id='wrong-model')), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'question model'):
                preflight(source, questions, root/'absent', root/'absent', root/'out')
            self.assertFalse((root/'out').exists())

    def test_all_945_selections_and_tamper_gate(self):
        # Synthetic scores only; real frozen manifest supplies identities, never labels.
        manifest = ROOT/'research/artifacts/fixed_pipeline_followup_manifest.csv'
        with manifest.open(encoding='utf-8', newline='') as handle:
            members = list(csv.DictReader(handle))
        with (ROOT/'research/artifacts/evalmuse_test_2600_calibrated_automatic_features.csv').open(
                encoding='utf-8', newline='') as handle:
            template = next(csv.DictReader(handle))
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            features, application, saved = root/'features.csv', root/'application.json', root/'freeze.json'
            rows = [{**template, **{k:r[k] for k in ('sample_id','prompt_group','generator','img_path')}}
                for r in members]
            with features.open('w', encoding='utf-8', newline='') as handle:
                writer = csv.DictWriter(handle, fieldnames=list(template))
                writer.writeheader()
                writer.writerows(rows)
            application.write_text(json.dumps(dict(human_labels_read=False, rows=2600,
                application_type='frozen_development_calibration_to_label_free_test',
                output_sha256=sha256(features), input_sha256=dict(calibration_receipt=sha256(
                    ROOT/'research/artifacts/evalmuse_replacement_400_calibration_receipt.json')))), encoding='utf-8')
            result = freeze(features, manifest, application)
            self.assertEqual(len(result['selections']), 945)
            self.assertFalse(result['human_labels_read'])
            self.assertEqual({e['budget'] for e in result['selections'] if e['pool']=='followup_heldout'}, {5,10,20})
            saved.write_text(json.dumps(result), encoding='utf-8')
            self.assertEqual(verify(saved, features, manifest, application), result)
            result['selections'][0]['selected_ids'][0] = 'tampered'
            saved.write_text(json.dumps(result), encoding='utf-8')
            with self.assertRaisesRegex(ValueError, 'freeze mismatch'):
                verify(saved, features, manifest, application)


if __name__ == '__main__':
    unittest.main()
