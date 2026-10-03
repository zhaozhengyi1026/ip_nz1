import copy
import unittest
from scripts.complete_followup_holistic_checks import augment


class CompletionTests(unittest.TestCase):
    def fixture(self):
        rows=[dict(sample_id=str(i),prompt_group=str(i),generator='g',img_path=str(i)+'.png') for i in range(2)]
        results=[dict(**r,normalized_yes_probability=.2+i*.3,generated_token_ids=[i]) for i,r in enumerate(rows)]
        original=dict(results=results,failures=[],determinism_repeat=None,batch_consistency=None)
        repeat=dict(sample_id='0',normalized_yes_probability=.25,generated_token_ids=[0])
        batch=dict(batch_size=2,scores=[dict(sample_id='0',normalized_yes_probability=.3),dict(sample_id='1',normalized_yes_probability=.6)])
        return original,repeat,batch,rows

    def test_preserves_scores_and_inputs(self):
        args=self.fixture(); before=copy.deepcopy(args)
        out=augment(*args)
        self.assertEqual(args,before)
        self.assertEqual(out['results'],args[0]['results'])
        self.assertAlmostEqual(out['determinism_repeat']['absolute_difference'],.05)
        self.assertAlmostEqual(out['batch_consistency']['maximum_absolute_difference'],.1)

    def test_rejects_wrong_repeat(self):
        args=self.fixture(); args[1]['sample_id']='1'
        with self.assertRaises(ValueError): augment(*args)

    def test_rejects_wrong_batch(self):
        args=self.fixture(); args[2]['scores'].reverse()
        with self.assertRaises(ValueError): augment(*args)

    def test_rejects_changed_identity_or_existing_checks(self):
        args=self.fixture(); args[0]['results'][1]['generator']='wrong'
        with self.assertRaises(ValueError): augment(*args)
        args=self.fixture(); args[0]['determinism_repeat']={}
        with self.assertRaises(ValueError): augment(*args)


if __name__=='__main__': unittest.main()
