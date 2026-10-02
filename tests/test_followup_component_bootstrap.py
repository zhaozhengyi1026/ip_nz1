from copy import deepcopy
import unittest
from scripts.bootstrap_followup_components import paired_components


class ComponentBootstrapTests(unittest.TestCase):
    def setUp(self):
        self.features={'a':dict(prompt_group='1',audited_score='.9'),
                       'b':dict(prompt_group='2',audited_score='.8')}
        self.labels={'a':dict(human_score_01='0'),'b':dict(human_score_01='0')}
        self.manifest={'a':dict(prompt_group='1',bootstrap_component='lexical_1'),
                       'b':dict(prompt_group='2',bootstrap_component='lexical_1')}

    def test_connected_prompts_resampled_together(self):
        before=deepcopy(self.features)
        result=paired_components(self.features,self.labels,self.manifest,{'a'},{'b'},replicates=20)
        self.assertEqual(result['cluster_count'],1)
        self.assertEqual(result['unique_prompt_groups'],2)
        self.assertEqual(result['cluster_unit'],'frozen_lexical_component')
        self.assertEqual(result['metrics']['error_recall']['ci95_low'],0)
        self.assertEqual(result['metrics']['error_recall']['ci95_high'],0)
        self.assertEqual(self.features,before)

    def test_unknown_membership_rejected(self):
        with self.assertRaises(ValueError):
            paired_components(self.features,self.labels,{'a':self.manifest['a']},{'a'},{'b'})

    def test_unfrozen_component_rejected(self):
        self.manifest['b'].pop('bootstrap_component')
        with self.assertRaises(ValueError):
            paired_components(self.features,self.labels,self.manifest,{'a'},{'b'})

    def test_same_prompt_cannot_split(self):
        self.features['b']['prompt_group']='1'
        self.manifest['b'].update(prompt_group='1',bootstrap_component='lexical_2')
        with self.assertRaises(ValueError):
            paired_components(self.features,self.labels,self.manifest,{'a'},{'b'})
