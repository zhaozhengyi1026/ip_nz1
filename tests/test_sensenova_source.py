import hashlib
import tempfile
import unittest
from pathlib import Path
from scripts.check_sensenova_source import validate


class SourceFreezeTests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]/'Temp'
        root.mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=root)
        self.source=Path(self.temp.name)
        package=self.source/'sensenova_u1';package.mkdir()
        files={}
        for i in range(12):
            path=package/f'module{i}.py';path.write_text('value = 1\n',encoding='utf-8')
            files[path.relative_to(self.source).as_posix()]=hashlib.sha256(path.read_bytes()).hexdigest()
        self.freeze=dict(upstream_commit='48bf8275478f2216d2e846f48bf7627bf56b1301',
                         revision='9feeeab8a2792514d109cd34589342a2cc1d4ab2',
                         files_sha256=files,weights_downloaded=False,source_executed=False)
        self.addCleanup(self.temp.cleanup)

    def test_all_files_verified_without_execution(self):
        self.assertFalse(validate(self.source,self.freeze)['source_executed'])

    def test_changed_source_rejected(self):
        (self.source/'sensenova_u1/module0.py').write_text('value = 2\n',encoding='utf-8')
        with self.assertRaises(ValueError):validate(self.source,self.freeze)

    def test_extra_source_rejected(self):
        (self.source/'sensenova_u1/extra.py').write_text('value = 1\n',encoding='utf-8')
        with self.assertRaises(ValueError):validate(self.source,self.freeze)


if __name__=='__main__':unittest.main()
