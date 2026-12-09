"""Synthetic paired-source/judge interactions and undefined-class checks."""
import unittest
from scripts import analyze_geneval2_judge_shift as m

def fixture():
    rows=[]
    for i,label in enumerate([0,0,1,1]):
        for source in m.SOURCES:
            scores={j:{k:float(label) for k in m.base.METHODS} for j in m.JUDGES}
            if source=='qwen_image':scores[m.JUDGES[0]]['vqascore']=float(1-label)
            rows.append({'prompt_id':'synthetic-'+str(i),'source':source,'label':label,'scores':scores})
    return rows

class ShiftTests(unittest.TestCase):
    def test_interaction_direction(self):
        r=m.points(fixture())
        self.assertEqual(r[m.JUDGES[0]]['I'],1)
        self.assertEqual(r[m.JUDGES[1]]['I'],0)
        self.assertEqual(r['earlier_minus_recent_I'],1)
    def test_class_degeneracy_is_undefined_not_zero(self):
        rows=fixture()
        for r in rows:
            if r['source']=='sdxl':r['label']=0
        point=m.points(rows);self.assertIsNone(point[m.JUDGES[0]]['I'])
        ci=m.bootstrap(rows,40,min_valid=10)
        self.assertEqual(ci['valid_replicates'][m.JUDGES[0]+'/I'],0)
        self.assertIsNone(ci['intervals_95_percentile'][m.JUDGES[0]+'/I'])
    def test_common_prompt_draw_keeps_source_and_judge_pairing(self):
        ci=m.bootstrap(fixture(),80,min_valid=20)
        self.assertEqual(ci['intervals_95_percentile']['earlier_minus_recent_I'],[1.,1.])
        self.assertGreater(ci['invalid_replicates']['earlier_minus_recent_I'],0)

if __name__=='__main__':unittest.main()
