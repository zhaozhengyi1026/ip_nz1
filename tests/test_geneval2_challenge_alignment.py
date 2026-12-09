import copy
import unittest
from scripts.analyze_geneval2_challenge_alignment import cluster_by_pair,relabel_cluster_metadata
from scripts.analyze_geneval2_human_alignment import describe

class ChallengeAlignmentTests(unittest.TestCase):
    def setUp(self):
        self.panel=[{'panel_schema':'geneval2_challenge_v1','prompt_id':v,'prompt':v,'pair_id':'pair',
                    'variant':v,'paired_seed':1006910,'source_row_index_0based':1000000,'atom_count':1,
                    'vqa_list':[['Are there any cups in the image?','Yes']],'skills':['object']} for v in ['a','b']]
        self.machine={g+v:{'prompt_id':v,'generator':g,'scores':{'vqascore':float(v=='a'),'tifa':float(v=='a'),
                      'soft_tifa_am':float(v=='a'),'soft_tifa_gm':float(v=='a')}} for g in ['x','y'] for v in ['a','b']}
    def test_pairing_preserves_original_input_and_keeps_all_four_images(self):
        before=copy.deepcopy(self.machine);out=cluster_by_pair(self.machine,self.panel)
        self.assertEqual(self.machine,before)
        self.assertEqual(len(out),4)
        self.assertEqual({r['prompt_id'] for r in out.values()},{'pair'})
        self.assertEqual({r['original_prompt_id'] for r in out.values()},{'a','b'})
    def test_missing_one_model_variant_is_rejected(self):
        del self.machine['xb']
        with self.assertRaises(ValueError):cluster_by_pair(self.machine,self.panel)
    def test_one_pair_bootstrap_retains_both_classes_in_every_draw(self):
        out=cluster_by_pair(self.machine,self.panel)
        rows=[{'prompt_id':r['prompt_id'],'label':int(r['original_prompt_id']=='a'),'scores':r['scores']} for r in out.values()]
        result=relabel_cluster_metadata(describe(rows,40,6910,10))
        self.assertEqual(result['images'],4);self.assertEqual(result['pair_clusters'],1)
        self.assertEqual(result['bootstrap']['valid_replicates'],40)
        self.assertEqual(result['bootstrap']['single_class_replicates'],0)
        self.assertEqual(result['bootstrap']['unit'],'pair_cluster_A_B_and_all_generators_together')

if __name__=='__main__':unittest.main()
