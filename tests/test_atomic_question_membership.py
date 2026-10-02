import hashlib
import json
import unittest
from scripts.verify_atomic_question_membership import verify


class AtomicQuestionMembershipTests(unittest.TestCase):
    def fixture(self):
        question = dict(id='a01', claim_id='c01', question='Is there a cat?', answer='Yes', type='object')
        source = dict(records=[dict(prompt_group='p', prompt='a cat', questions=[question])], failures=[])
        data = json.dumps(source).encode()
        manifest = [dict(sample_id='s', prompt_group='p', prompt='a cat', generator='g', img_path='g/p.png')]
        row = dict(manifest[0], questions=[dict(question)], atomic_question_count=1, atomic_invalid_count=0)
        scoring = dict(question_artifact_sha256=hashlib.sha256(data).hexdigest(), failures=[], results=[row])
        return scoring, source, manifest, data

    def test_complete_membership(self):
        self.assertEqual(verify(*self.fixture())['questions_verified'], 1)

    def test_omitted_question_rejected_even_with_matching_reported_count(self):
        scoring, source, manifest, data = self.fixture()
        scoring['results'][0]['questions'] = []
        scoring['results'][0]['atomic_question_count'] = 0
        with self.assertRaises(ValueError):
            verify(scoring, source, manifest, data)

    def test_wrong_image_or_expected_answer_rejected(self):
        for field in ('image', 'answer'):
            scoring, source, manifest, data = self.fixture()
            if field == 'image':
                scoring['results'][0]['img_path'] = 'g/other.png'
            else:
                scoring['results'][0]['questions'][0]['answer'] = 'No'
            with self.assertRaises(ValueError):
                verify(scoring, source, manifest, data)
