import hashlib
import tempfile
import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from freeze_resource_control_cohort import select
from scripts.atomic_claims import validate_claims,validate_questions


class CohortTests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]/'Temp';root.mkdir(exist_ok=True)
        self.temp=tempfile.TemporaryDirectory(dir=root);self.addCleanup(self.temp.cleanup)
        self.images=Path(self.temp.name);(self.images/'image.png').write_bytes(b'synthetic hash fixture')
        self.rows=[dict(sample_id=f'{i:04d}',prompt_group='group',prompt='a cat',generator='fixture',
                        img_path='image.png',split='replacement_development') for i in range(400)]
        claims=validate_claims('a cat',{'claims':[dict(id='c01',source_text='cat',claim='A cat is present.',
            answer='Yes',type='object',visually_verifiable=True,invalid_reason='')]})
        questions=validate_questions({'questions':[dict(claim_id='c01',question='Is a cat present?')]},claims)
        self.artifact=dict(schema_version=9,records=[dict(prompt_group='group',prompt='a cat',claims=claims,questions=questions)],failures=[])

    def test_fixed_order_and_image_hash(self):
        cohort=select(list(reversed(self.rows)),self.artifact,self.images,count=4)
        self.assertEqual([r['sample_id'] for r in cohort],['0000','0001','0002','0003'])
        self.assertEqual(cohort[0]['image_sha256'],hashlib.sha256(b'synthetic hash fixture').hexdigest())

    def test_failed_questions_do_not_remove_images(self):
        self.artifact['records']=[]
        self.artifact['failures']=[dict(prompt_group='group',prompt='a cat',error='synthetic failure')]
        cohort=select(self.rows,self.artifact,self.images,count=4)
        self.assertEqual(len(cohort),4)
        self.assertTrue(all(not r['atomic_available'] and r['atomic_failure'] for r in cohort))

    def test_wrong_split_and_unsafe_path_rejected(self):
        self.rows[0]['split']='test'
        with self.assertRaises(ValueError):select(self.rows,self.artifact,self.images,count=4)
        self.rows[0].update(split='replacement_development',img_path='../outside.png')
        with self.assertRaises(ValueError):select(self.rows,self.artifact,self.images,count=4)


if __name__=='__main__':unittest.main()
