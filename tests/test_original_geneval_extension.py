"""The extension must be the fixed complement of the reviewed bridge."""
import copy,importlib.util
from pathlib import Path
import unittest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('prepare',ROOT/'scripts/prepare_original_geneval_bridge.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def fixture():
    categories=['single_object','two_object','counting','colors','position','color_attr']
    rows=[]
    for bridge,translations in [(True,m.TRANSLATIONS),(False,m.EXTENSION_TRANSLATIONS)]:
        per_category=1 if bridge else 3
        for i,key in enumerate(translations):
            source=int(key.split('-')[1])
            rows.append({'prompt_id':key,'bridge_subset':bridge,'category':categories[i//per_category],
                         'source_row_index_0based':source,'seed_for_new_generation':6910+source})
    return {'prompts':rows}

class ExtensionTests(unittest.TestCase):
    def test_fixed_complement_and_balanced_grid(self):
        design=fixture()
        bridge,_=m.selected_prompts(design,'bridge');extra,tr=m.selected_prompts(design,'remainder')
        self.assertEqual((len(bridge),len(extra)),(6,18))
        self.assertFalse({r['prompt_id'] for r in bridge}&{r['prompt_id'] for r in extra})
        self.assertEqual({r['prompt_id'] for r in bridge+extra},{r['prompt_id'] for r in design['prompts']})
        for r in extra:
            self.assertEqual(r['seed_for_new_generation'],6910+r['source_row_index_0based'])
            self.assertTrue(tr[r['prompt_id']])
        for c in {r['category'] for r in extra}:self.assertEqual(sum(r['category']==c for r in extra),3)

    def test_unknown_id_cannot_replace_frozen_prompt(self):
        design=fixture();design['prompts'][-1]['prompt_id']='ge1-99999'
        with self.assertRaises(AssertionError):m.selected_prompts(design,'remainder')

    def test_missing_category_cannot_be_hidden_by_total_count(self):
        design=copy.deepcopy(fixture());design['prompts'][-1]['category']='single_object'
        with self.assertRaises(AssertionError):m.selected_prompts(design,'remainder')

if __name__=='__main__':unittest.main()
