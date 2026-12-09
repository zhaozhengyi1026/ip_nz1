"""Synthetic checks of reference exclusions, paired inference and export provenance."""
import copy
import importlib.util
from pathlib import Path
import unittest

spec=importlib.util.spec_from_file_location('alignment',Path(__file__).resolve().parents[1]/'scripts/analyze_original_geneval_human_alignment.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

def grid(prompts=1):
    return [dict(prompt_id=f'{c}-{i}',category=c,source=s,A=0,H=1)
            for c in m.CATEGORIES for i in range(prompts) for s in m.SOURCES]

class AlignmentTests(unittest.TestCase):
    def test_false_negative_sign_and_uncertain_exclusion(self):
        r=m.describe([{'A':0,'H':1},{'A':1,'H':None}])
        self.assertEqual((r['fn'],r['fp'],r['unresolved']),(1,0,1))
        self.assertEqual(r['signed_bias_micro'],-1)
        self.assertEqual(r['auto_accept_rate_all_images'],.5)

    def test_missing_category_does_not_become_five_category_mean(self):
        rows=[r for r in grid() if r['source']=='sdxl']
        rows[0]['H']=None
        result=m.source_summary(rows)
        self.assertIsNone(result['signed_bias_six_category_equal_weight'])
        self.assertEqual(result['missing_categories_for_equal_weight'],['single_object'])

    def test_single_prompt_strata_cannot_produce_confidence_interval(self):
        result=m.bootstrap(grid(),20,min_valid=10)
        self.assertEqual(result['replicates_attempted'],0)
        self.assertTrue(all(v is None for v in result['intervals_95_percentile'].values()))

    def test_paired_sources_preserved_in_each_category_draw(self):
        rows=grid(2)
        for r in rows:
            r['A']=int(r['prompt_id'].endswith('-1'))
        result=m.bootstrap(rows,50,min_valid=20)
        self.assertEqual(result['valid_replicates'],{k:50 for k in m.CONTRASTS})
        self.assertEqual(result['intervals_95_percentile'],{k:[0.,0.] for k in m.CONTRASTS})

    def test_export_origin_identity_and_completeness(self):
        identity={'study_kind':'original_geneval_drift_bridge','protocol_sha256':'p','items':[{'item_id':'i','image_sha256':'h'}]}
        doc={'schema_version':1,'study_kind':identity['study_kind'],'data_origin':'human_review','blind':True,
             'review_set_sha256':'identity','protocol_sha256':'p','review_protocol':'original_geneval_bridge_whole_only_v1',
             'reviewer_id':'synthetic-person','reviews':[{'item_id':'i','image_sha256':'h','judgment_complete':True,
             'holistic_answer':'uncertain','visual_notes':'','answered_at':'2026-11-07T10:00:00+08:00'}]}
        self.assertEqual(m.validate_export(doc,identity,'identity')[1]['i']['holistic_answer'],'uncertain')
        for field,value in [('data_origin','synthetic_test'),('review_set_sha256','wrong'),('reviews',[])]:
            bad=copy.deepcopy(doc);bad[field]=value
            with self.subTest(field=field),self.assertRaises(ValueError):m.validate_export(bad,identity,'identity')
        bad=copy.deepcopy(doc);bad['reviews'][0]['answered_at']='2026-11-07T10:00:00'
        with self.assertRaises(ValueError):m.validate_export(bad,identity,'identity')

if __name__=='__main__':unittest.main()
