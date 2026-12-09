import hashlib,json,unittest,uuid
from pathlib import Path
from datetime import datetime
from scripts.probe_geneval2_earlier_judge import verify_file

class MetadataTests(unittest.TestCase):
    def setUp(self):
        self.root=Path('Temp/runs')/datetime.now().strftime('%Y%m%d')/('earlier-metadata-test-'+uuid.uuid4().hex)
        self.root.mkdir(parents=True);self.path=self.root/'metadata.json';self.raw=b'{"synthetic":true}'
        self.path.write_bytes(self.raw)
    def test_git_blob_identity_and_length(self):
        entry={'size':len(self.raw),'blobId':hashlib.sha1(b'blob '+str(len(self.raw)).encode()+b'\0'+self.raw).hexdigest()}
        verify_file(self.path,entry)
        with self.assertRaises(ValueError):verify_file(self.path,{**entry,'size':len(self.raw)+1})
        with self.assertRaises(ValueError):verify_file(self.path,{**entry,'blobId':'0'*40})
    def test_lfs_full_hash_required(self):
        entry={'size':len(self.raw),'lfs':{'sha256':hashlib.sha256(self.raw).hexdigest()}}
        verify_file(self.path,entry)
        with self.assertRaises(ValueError):verify_file(self.path,{**entry,'lfs':{'sha256':'0'*64}})

if __name__=='__main__':unittest.main()
