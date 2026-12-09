import unittest
from scripts.design_geneval2_challenge_candidates import build_candidates

class ChallengeCandidateTests(unittest.TestCase):
    def test_small_complete_plan_is_not_fabricated_image_evidence(self):
        d=build_candidates()
        self.assertEqual((d['pair_count'],d['prompts'],d['planned_images_for_two_generators']),(14,28,56))
        self.assertEqual((d['generated_images'],d['human_reviewed_images']),(0,0))
        ids=[v['candidate_id'] for p in d['pairs'] for v in p['variants']]
        self.assertEqual(len(ids),len(set(ids)))
    def test_count_control_and_context_keep_required_counts_comparable(self):
        d=build_candidates();p={p['condition']:p for p in d['pairs'] if p['family']=='count' and p['split']=='development'}
        self.assertEqual(p['ordinary_2_vs_3']['shared_contrast_probe']['prompt_required_answers'],['two','three'])
        for name in ['clear_5_vs_6','context_5_vs_6']:
            self.assertEqual(p[name]['shared_contrast_probe']['prompt_required_answers'],['five','six'])
    def test_shared_probe_flips_for_attribute_and_direction_swaps(self):
        for p in build_candidates()['pairs']:
            if p['family']!='count':
                self.assertEqual(p['shared_contrast_probe']['prompt_required_answers'],['Yes','No'])
                self.assertNotEqual(p['variants'][0]['prompt'],p['variants'][1]['prompt'])

if __name__=='__main__':unittest.main()
