"""Synthetic fixture tests only: never human efficacy evidence."""
import base64
from datetime import datetime
import hashlib
import io
import json
from pathlib import Path
import unittest
import uuid
from unittest.mock import patch

from PIL import Image, PngImagePlugin
from scripts import build_geneval2_blind_review as builder
from scripts import translate_geneval2_pilot as translate
from scripts.audit_geneval2_reproduction import answers as aliases


class BlindPackageTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path('Temp/runs')/datetime.now().strftime('%Y%m%d')/('geneval2-review-synthetic-tests-'+uuid.uuid4().hex)
        cls.root.mkdir(parents=True, exist_ok=False)

    def setUp(self):
        self.case = self.root/uuid.uuid4().hex
        self.case.mkdir()
        self.panel = [{'prompt_id': 'p0', 'prompt': 'two red cups', 'vqa_list': [['How many cups?', 'two']]}]
        self.translated = {'p0': {'prompt_id': 'p0', 'prompt_en': 'two red cups', 'prompt_zh': '两个红杯子',
                                 'questions': [{'question_en': 'How many cups?', 'question_zh': '有几个杯子？',
                                                'expected_en': 'two', 'expected_zh': '两个'}]}}
        self.translation_path = self.case/'translations.json'
        self.translation_path.write_bytes(builder.json_bytes({'schema_version': 1, 'items': list(self.translated.values())}))
        self.panel_path = self.case/'panel.json'
        self.panel_path.write_bytes(builder.json_bytes(self.panel))
        self.image = self.case/'original.png'
        meta = PngImagePlugin.PngInfo()
        meta.add_text('secret_model', 'private-synthetic-model')
        im = Image.new('RGB', (16, 12), 'red')
        im.putpixel((0, 0), (0, 200, 100))
        im.save(self.image, pnginfo=meta)
        self.rows = [{'sample_id': 'private-synthetic-model-p0', 'prompt_id': 'p0',
                      'generator': 'private-synthetic-model@rev', 'image_path': self.image,
                      'image_sha256': builder.file_hash(self.image), 'panel_row': self.panel[0]}]

    def payload(self):
        return builder.prepare_payload(self.rows, self.translated, builder.file_hash(self.panel_path), 'synthetic_test')

    def test_public_fields_are_allowlisted_without_machine_or_private_ids(self):
        identity, payload = self.payload()
        serialized = json.dumps(payload)
        for forbidden in ['private-synthetic-model', 'prompt_id', 'sample_id', 'generator', 'soft_tifa', 'scores']:
            self.assertNotIn(forbidden, serialized)
        self.assertIn('private-synthetic-model', identity.decode())
        self.assertEqual(hashlib.sha256(identity).hexdigest(), payload['review_set_sha256'])
        self.assertEqual(payload['data_origin'], 'synthetic_test')

    def test_stripping_metadata_preserves_pixels(self):
        _, payload = self.payload()
        raw = base64.b64decode(payload['items'][0]['image'].split(',', 1)[1])
        self.assertNotIn(b'private-synthetic-model', raw)
        with Image.open(io.BytesIO(raw)) as clean, Image.open(self.image) as original:
            self.assertEqual(clean.tobytes(), original.tobytes())
            self.assertNotIn('secret_model', clean.info)
        self.assertEqual(hashlib.sha256(raw).hexdigest(), payload['items'][0]['display_image_sha256'])
        self.assertNotEqual(hashlib.sha256(raw).hexdigest(), self.rows[0]['image_sha256'])

    def test_random_ids_are_not_deterministic_model_aliases(self):
        first = self.payload()[1]['items'][0]['item_id']
        second = self.payload()[1]['items'][0]['item_id']
        self.assertNotEqual(first, second)
        self.assertRegex(first, r'^item-[0-9a-f]{24}$')

    def test_duplicate_sample_and_duplicate_pair_rejected(self):
        self.rows.append(self.rows[0].copy())
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.payload()
        self.rows[-1]['sample_id'] = 'another'
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            self.payload()

    def test_image_tampering_rejected(self):
        self.rows[0]['image_sha256'] = '0'*64
        with self.assertRaisesRegex(ValueError, 'checksum'):
            self.payload()

    def test_translation_source_and_complete_coverage(self):
        self.assertEqual(builder.translations_for(self.panel, self.translation_path), self.translated)
        for mutation in ('prompt', 'answer', 'count', 'duplicate', 'missing_chinese'):
            rows = json.loads(json.dumps(list(self.translated.values())))
            if mutation == 'prompt': rows[0]['prompt_en'] = 'wrong'
            if mutation == 'answer': rows[0]['questions'][0]['expected_en'] = 'one'
            if mutation == 'count': rows[0]['questions'] = []
            if mutation == 'duplicate': rows *= 2
            if mutation == 'missing_chinese': rows[0]['questions'][0]['question_zh'] = ''
            self.translation_path.write_bytes(builder.json_bytes({'schema_version': 1, 'items': rows}))
            with self.assertRaises(ValueError, msg=mutation):
                builder.translations_for(self.panel, self.translation_path)

    def test_collect_rejects_single_model_and_partial_canary(self):
        with self.assertRaisesRegex(ValueError, 'both'):
            builder.collect(self.panel_path, Path('unused'), {}, Path('unused'), Path('unused'))
        with patch.object(builder, 'verify', return_value={'complete': False}):
            with self.assertRaisesRegex(ValueError, 'full generation'):
                builder.collect(self.panel_path, Path('unused'), {'sdxl': Path('unused'), 'qwen_image': Path('unused')}, Path('unused'), Path('unused'))

    def test_private_map_cannot_be_packaged_or_overwritten(self):
        output = self.case/'output'
        args = (self.panel_path, Path('unused'), {}, Path('unused'), Path('unused'), self.translation_path, output)
        with self.assertRaisesRegex(ValueError, 'outside'):
            builder.build(*args, output/'identities.json')
        with self.assertRaisesRegex(ValueError, 'data/human_reviews'):
            builder.build(*args, self.case/'identities.json')
        output.mkdir()
        with self.assertRaises(FileExistsError):
            builder.build(*args, self.case/'identities.json')

    def test_make_browser_fixture(self):
        identity, payload = self.payload()
        # Second distinct item, same prompt, tests browser identity/order, not power.
        self.rows.append({**self.rows[0], 'sample_id': 'another-synthetic-model-p0', 'generator': 'another-synthetic-model@rev'})
        identity, payload = self.payload()
        template = Path('scripts/templates/geneval2_review.html').read_text(encoding='utf-8')
        encoded = json.dumps(payload, ensure_ascii=False).replace('<', '\\u003c')
        (self.case/'index.html').write_text(template.replace('/*__REVIEW_DATA__*/null', encoded), encoding='utf-8')
        (self.case/'identity.json').write_bytes(identity)
        (self.case/'panel.json').write_bytes(builder.json_bytes(self.panel))
        machine = {}
        for row in self.rows:
            machine[row['sample_id']] = {k: row[k] for k in ('sample_id', 'prompt_id', 'generator', 'image_sha256')}
            machine[row['sample_id']].update(panel_sha256=builder.file_hash(self.panel_path), soft_atoms=[.5],
                queries=[{'text': q+' Answer in one word.', 'aliases': aliases(q, a)} for q, a in self.panel[0]['vqa_list']])
        (self.case/'machine.json').write_bytes(builder.json_bytes(machine))
        (self.case/'fixture.json').write_bytes(builder.json_bytes({'kind': 'synthetic_test_only', 'html': str(self.case/'index.html')}))

    def test_translation_rules_fail_closed_and_preserve_relations(self):
        self.assertEqual(translate.question_zh('How many sheeps are in the image?'), '图中有多少绵羊？')
        self.assertEqual(translate.question_zh('Are the bears to the left of the car?'), '熊在汽车左边吗？')
        self.assertEqual(translate.question_zh('Is the sheep jumping over the cows?'), '绵羊在跳过牛吗？')
        self.assertEqual(translate.question_zh('Are the turtles playing with the cows?'), '乌龟在和牛玩耍吗？')
        self.assertEqual(translate.question_zh('Are the cars metal?'), '汽车是金属制的吗？')
        for question in ['How many dragons are in the image?', 'Is the cow above the truck?', 'unsupported']:
            with self.assertRaises(ValueError):
                translate.question_zh(question)
        with self.assertRaisesRegex(ValueError, 'frozen'):
            translate.translate(self.panel)

    def test_full_frozen_translation_english_unchanged(self):
        panel_path = Path('Temp/runs/20261019/geneval2-reproduction-audit-1650/pilot_panel.json')
        if not panel_path.exists():
            self.skipTest('private frozen pilot unavailable; synthetic rule tests still run')
        panel = json.loads(panel_path.read_text(encoding='utf-8'))
        result = translate.translate(panel)
        self.assertEqual(len(result['items']), 64)
        self.assertEqual(sum(len(r['questions']) for r in result['items']), 470)
        for source, target in zip(panel, result['items']):
            self.assertEqual(source['prompt'], target['prompt_en'])
            self.assertEqual(source['vqa_list'], [[q['question_en'], q['expected_en']] for q in target['questions']])
            self.assertTrue(all(q['question_zh'].endswith('？') for q in target['questions']))


if __name__ == '__main__':
    unittest.main()
