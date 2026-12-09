import importlib.util
from pathlib import Path
import unittest
spec=importlib.util.spec_from_file_location('summary',Path(__file__).resolve().parents[1]/'scripts/summarize_geneval2_compositionality.py')
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def row(label,atoms,hard):
    return dict(label=label,prompt_id='paired-prompt',human_atoms=atoms,hard_atoms=hard,soft_atoms=[.7]*len(atoms),
                scores={k:.7 for k in m.METHODS},bulk_event=False)

class SummaryTests(unittest.TestCase):
    def test_uncertain_is_not_failure_or_extra_independent_image(self):
        out=m.summarize([row(None,[1,None],[True,False]),row(0,[1,0],[True,True])])
        self.assertEqual((out['images'],out['prompt_clusters'],out['reference_definite_images']),(2,1,1))
        self.assertEqual((out['condition_answers'],out['definite_conditions'],out['hard_condition_fp']),(4,3,1))
        self.assertIsNone(out['auroc_descriptive']['vqascore'])

    def test_zero_denominators_and_false_rejections(self):
        out=m.summarize([row(1,[1,1],[True,False])])
        self.assertIsNone(out['hard_condition_fpr'])
        self.assertEqual(out['hard_condition_fnr'],.5)
        self.assertEqual(out['human_prompt_rate'],1)
        self.assertEqual(out['human_condition_rate'],1)

if __name__=='__main__':unittest.main()
