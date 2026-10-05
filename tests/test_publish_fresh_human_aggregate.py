import copy
import json
import sys
import unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from publish_fresh_human_aggregate import aggregate


class PublicAggregateTest(unittest.TestCase):
    def fixture(self):
        public=json.loads((ROOT/'research/artifacts/fresh_human_panel_aggregate_2026-10-05.json').read_text())
        row=dict(yes=7,no=0,uncertain=0,unanswered=0,requirements=7,category='count')
        summary=dict(complete_export=True,clusters=12,images=[copy.deepcopy(row) for _ in range(48)],
                     models=public['human_by_generator'],categories=public['human_by_prompt_category'],
                     judges={},input_sha256=public['input_sha256'],reviewer_id='DO_NOT_EXPORT')
        return summary,copy.deepcopy(public['paired'])

    def test_private_extra_fields_do_not_escape(self):
        summary,paired=self.fixture()
        paired['reviewer_id']='DO_NOT_EXPORT'
        paired['results']['all']['private_notes']='DO_NOT_EXPORT'
        summary['input_sha256']['reviewer_id']='DO_NOT_EXPORT'
        result=aggregate(summary,paired)
        self.assertNotIn('DO_NOT_EXPORT',json.dumps(result))
        self.assertEqual(result['answers']['yes'],336)

    def test_hash_content_not_private_text(self):
        summary,paired=self.fixture()
        summary['input_sha256']['annotations']='DO_NOT_EXPORT'
        with self.assertRaises(ValueError):aggregate(summary,paired)


if __name__=='__main__':unittest.main()
