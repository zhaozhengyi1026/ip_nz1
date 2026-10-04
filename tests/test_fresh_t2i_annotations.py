import copy
import unittest
from scripts.check_fresh_t2i_annotations import validate,DATASET,RUBRIC_SHA


class FreshAnnotationTests(unittest.TestCase):
    def setUp(self):
        self.rubric={'prompts':[{'prompt_id':'p01','criteria':[{'criterion_id':'p01-c01'},{'criterion_id':'p01-c02'}]}]}
        self.images=[dict(image_id=f'r{i:03d}',prompt_id='p01') for i in range(1,49)]
        self.rows=[dict(dataset_id=DATASET,rubric_sha256=RUBRIC_SHA,reviewer_id='synthetic_unit_fixture',
                        image_id=r['image_id'],criterion_id=c['criterion_id'],answer='yes',
                        answered_at_utc='2026-10-04T00:00:00.000Z')
                   for r in self.images for c in self.rubric['prompts'][0]['criteria']]

    def test_uncertain_is_not_no(self):
        self.rows[0]['answer']='uncertain'
        report=validate(self.rows,self.images,self.rubric)
        self.assertEqual(report['answer_counts']['no'],0)
        self.assertEqual(report['images'][0]['descriptive_satisfaction_lower'],.5)
        self.assertEqual(report['images'][0]['descriptive_satisfaction_upper'],1)
        self.assertFalse(report['bounds_are_confidence_intervals'])

    def test_unanswered_has_no_complete_image_score(self):
        self.rows[0].update(answer='',answered_at_utc='')
        report=validate(self.rows,self.images,self.rubric)
        self.assertIsNone(report['images'][0]['descriptive_satisfaction_lower'])
        self.assertFalse(report['complete_export'])
        self.assertEqual(report['completed_images'],47)

    def test_wrong_scope_duplicate_and_chinese_values_rejected(self):
        for key,value in (('dataset_id','wrong'),('rubric_sha256','wrong'),('answer','符合'),
                          ('answered_at_utc','2026-10-04T00:00:00+08:00')):
            rows=copy.deepcopy(self.rows);rows[0][key]=value
            with self.assertRaises(ValueError):validate(rows,self.images,self.rubric)
        with self.assertRaises(ValueError):validate(self.rows+[self.rows[0]],self.images,self.rubric)

    def test_browser_fixture_is_rejected(self):
        for row in self.rows:row['reviewer_id']='browser_test_only'
        with self.assertRaises(ValueError):validate(self.rows,self.images,self.rubric)

    def test_missing_times_are_not_invented(self):
        for row in self.rows:row.pop('answered_at_utc')
        self.assertEqual(validate(self.rows,self.images,self.rubric)['recorded_answer_times'],0)


if __name__=='__main__':unittest.main()
