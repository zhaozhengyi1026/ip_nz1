import csv
import hashlib
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


class DownloadSnapshotTests(unittest.TestCase):
    def test_complete_only_corruption_and_overwrite_gates(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            images = root/'images'
            images.mkdir()
            payload = b'completed synthetic bytes'
            (images/'complete.png').write_bytes(payload)
            (images/'partial.png').write_bytes(b'in-progress')
            manifest, log = root/'manifest.csv', root/'download.log'
            with manifest.open('w', encoding='utf-8', newline='') as handle:
                writer = csv.DictWriter(handle, fieldnames=['sample_id','img_path'])
                writer.writeheader()
                writer.writerows([dict(sample_id='a',img_path='complete.png'), dict(sample_id='b',img_path='partial.png')])
            log.write_text(f'downloaded complete.png: {len(payload)} bytes, sha256={hashlib.sha256(payload).hexdigest()}\n'
                'downloading partial.png\n', encoding='utf-8')
            script = Path(__file__).resolve().parents[1]/'scripts/snapshot_followup_downloads.py'
            command = [sys.executable,str(script),'--manifest',str(manifest),'--image-root',str(images),
                '--log',str(log),'--output-prefix',str(root/'snapshot')]
            first = subprocess.run(command, capture_output=True, text=True)
            self.assertEqual(first.returncode,0,first.stderr)
            self.assertEqual((root/'snapshot.files.txt').read_text(encoding='utf-8'),'complete.png\n')
            exclusion = root/'exclude.txt'
            exclusion.write_text('complete.png\n',encoding='utf-8')
            excluded_command = command[:-1]+[str(root/'excluded'),'--exclude-files-from',str(exclusion)]
            self.assertNotEqual(subprocess.run(excluded_command,capture_output=True).returncode,0)
            self.assertFalse((root/'excluded.files.txt').exists())
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            (images/'complete.png').write_bytes(b'corrupt')
            command[-1] = str(root/'second')
            self.assertNotEqual(subprocess.run(command,capture_output=True).returncode,0)
            self.assertFalse((root/'second.files.txt').exists())
