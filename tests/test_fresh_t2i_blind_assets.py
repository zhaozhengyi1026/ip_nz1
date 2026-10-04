import csv
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from check_fresh_t2i_blind_assets import validate


class BlindAssetTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1] / 'Temp'
        root.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=root)
        self.folder = Path(self.temp.name)
        (self.folder / 'images').mkdir()
        (self.folder / 'README.txt').write_text('Share only this folder.', encoding='utf-8')
        self.panel = {'prompts': [{'prompt_id': f'p{i:02d}', 'prompt': f'Prompt {i}'} for i in range(1, 13)]}
        rows = []
        for i in range(1, 49):
            raw = f'image {i}'.encode()
            name = f'images/r{i:03d}.png'
            (self.folder / name).write_bytes(raw)
            p = self.panel['prompts'][(i-1)//4]
            rows.append(dict(image_id=f'r{i:03d}', prompt_id=p['prompt_id'], prompt=p['prompt'],
                             image_file=name, image_sha256=hashlib.sha256(raw).hexdigest()))
        with (self.folder / 'images.csv').open('w', encoding='utf-8-sig', newline='') as handle:
            writer = csv.DictWriter(handle, fieldnames=list(rows[0]))
            writer.writeheader()
            writer.writerows(rows)
        self.addCleanup(self.temp.cleanup)

    def test_complete_share_folder(self):
        self.assertEqual(validate(self.folder, self.panel)['images'], 48)

    def test_private_mapping_in_share_folder_rejected(self):
        (self.folder / 'PRIVATE_identity_map.csv').write_text('model,seed', encoding='utf-8')
        with self.assertRaises(ValueError): validate(self.folder, self.panel)

    def test_machine_scores_in_share_folder_rejected(self):
        (self.folder / 'scores.jsonl').write_text('{}', encoding='utf-8')
        with self.assertRaises(ValueError): validate(self.folder, self.panel)

    def test_changed_image_rejected(self):
        (self.folder / 'images/r001.png').write_bytes(b'changed')
        with self.assertRaises(ValueError): validate(self.folder, self.panel)


if __name__ == '__main__': unittest.main()
