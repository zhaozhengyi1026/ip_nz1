"""Synthetic answers only; no experimental image or human data access."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from summarize_fresh_human_panel import summarize,compare_judge
from check_fresh_t2i_annotations import DATASET,RUBRIC_SHA


class SummaryTest(unittest.TestCase):
    def setUp(self):
        self.panel={'prompts':[dict(prompt_id=f'p{i:02d}',category=f'c{(i-1)//2}') for i in range(1,13)]}
        self.rubric={'prompts':[dict(prompt_id=p['prompt_id'],criteria=[dict(criterion_id=f'k{j}') for j in range(1,3 if i%2 else 5)])
                                for i,p in enumerate(self.panel['prompts'])]}
        self.images=[];self.mapping=[];self.rows=[]
        for p in self.rubric['prompts']:
            for channel in ('flux2','ming'):
                for seed in (6910,6911):
                    image=f'r{len(self.images)+1:03d}'
                    self.images.append(dict(image_id=image,prompt_id=p['prompt_id']))
                    self.mapping.append(dict(image_id=image,channel=channel,seed=seed))
                    for criterion in p['criteria']:
                        self.rows.append(dict(image_id=image,criterion_id=criterion['criterion_id'],reviewer_id='synthetic_fixture',
                                              dataset_id=DATASET,rubric_sha256=RUBRIC_SHA,answer='yes'))

    def run_summary(self):return summarize(self.rows,self.images,self.rubric,self.mapping,self.panel)

    def test_all_yes_and_all_categories(self):
        r=self.run_summary()
        self.assertEqual(len(r['categories']),6)
        self.assertEqual(len(r['paired_prompt_bounds']),12)
        self.assertEqual(r['models']['flux2']['image_equal_weight_lower'],1)
        self.assertEqual(r['paired_prompt_bounds']['p01']['flux_minus_ming_lower'],0)

    def test_uncertain_bounds_and_missing_not_imputed(self):
        self.rows[0]['answer']='uncertain'
        r=self.run_summary()
        self.assertLess(r['models']['flux2']['image_equal_weight_lower'],1)
        self.assertEqual(r['models']['flux2']['image_equal_weight_upper'],1)
        self.rows[0]['answer']=''
        r=self.run_summary()
        self.assertIsNone(r['models']['flux2']['image_equal_weight_lower'])
        self.assertIsNone(r['paired_prompt_bounds']['p01']['flux_minus_ming_lower'])

    def test_duplicate_mapping_rejected(self):
        self.mapping[-1]=self.mapping[0]
        with self.assertRaises(ValueError):self.run_summary()

    def test_equal_image_not_requirement_weight(self):
        for row in self.rows:
            if self.images[int(row['image_id'][1:])-1]['prompt_id']=='p01':row['answer']='no'
        self.assertAlmostEqual(self.run_summary()['models']['flux2']['image_equal_weight_lower'],11/12)

    def test_judge_uncertainty_and_low_mass_retained(self):
        scores=[]
        by_id={m['image_id']:m for m in self.mapping}
        images={r['image_id']:r for r in self.images}
        for row in self.rows:
            identity=by_id[row['image_id']]
            scores.append(dict(channel=identity['channel'],prompt_id=images[row['image_id']]['prompt_id'],
                seed=identity['seed'],criterion_id=row['criterion_id'],yes_probability=.05,no_probability=.05,
                yes_no_mass=.1,normalized_yes=.5,inference_seconds=1,input_tokens=1,output_tokens=1,answer='maybe'))
        self.rows[0]['answer']='uncertain';self.rows[1]['answer']=''
        r=compare_judge(self.rows,self.images,self.mapping,self.rubric,scores)['images']['r001']
        self.assertEqual(r['human_uncertain'],1)
        self.assertEqual(r['human_unanswered'],1)
        self.assertEqual(r['low_binary_mass'],4)
        self.assertEqual(r['certain_compared'],2)
        self.assertEqual(r['mismatches'],0)


if __name__=='__main__':unittest.main()
