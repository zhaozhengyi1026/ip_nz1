"""Archive boundary checks only; no installs or GPU operations."""
from pathlib import Path
import hashlib,io,tarfile,tempfile,unittest
from datetime import datetime
import uuid
from scripts.run_original_geneval_sm90_probe import extract_source

class SourceArchiveTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.workspace=Path('Temp/runs')/datetime.now().strftime('%Y%m%d')/('sm90-source-tests-'+uuid.uuid4().hex[:10])
        cls.workspace.mkdir(parents=True,exist_ok=False)
    def run_archive(self,name,link=False,wrong_hash=False):
        with tempfile.TemporaryDirectory(dir=self.workspace) as folder:
            root=Path(folder);archive=root/'source.tar.gz'
            with tarfile.open(archive,'w:gz') as tar:
                entry=tarfile.TarInfo(name)
                if link:
                    entry.type=tarfile.SYMTYPE;entry.linkname='/outside'
                    tar.addfile(entry)
                else:
                    entry.size=2;tar.addfile(entry,io.BytesIO(b'ok'))
            sha=hashlib.sha256(archive.read_bytes()).hexdigest()
            result=extract_source(archive,root/'extracted','0'*64 if wrong_hash else sha,'abc')
            self.assertEqual((result/'setup.py').read_text(),'ok')
    def test_verified_regular_source(self):self.run_archive('mmcv-abc/setup.py')
    def test_parent_escape_rejected(self):
        with self.assertRaisesRegex(ValueError,'unsafe'):self.run_archive('mmcv-abc/../../outside')
    def test_backslash_escape_rejected(self):
        with self.assertRaisesRegex(ValueError,'unsafe'):self.run_archive('mmcv-abc/..\\outside')
    def test_link_rejected(self):
        with self.assertRaisesRegex(ValueError,'links'):self.run_archive('mmcv-abc/link',link=True)
    def test_checksum_mismatch_rejected(self):
        with self.assertRaisesRegex(ValueError,'checksum'):self.run_archive('mmcv-abc/setup.py',wrong_hash=True)

if __name__=='__main__':unittest.main()
