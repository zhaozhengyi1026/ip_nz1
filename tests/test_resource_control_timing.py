import json
import unittest
from pathlib import Path
from scripts.run_resource_control_timing import plan,PHASES
from scripts.exploratory_prompt_templates import ATOMIC_ORIGINAL


class ResourcePlanTests(unittest.TestCase):
    def setUp(self):
        root=Path(__file__).resolve().parents[1]
        self.cohort=json.loads((root/'research/artifacts/resource_control_development_cohort_2026-10-04.json').read_text(encoding='utf-8'))

    def test_all_failures_remain_in_atomic_grid(self):
        calls=plan(self.cohort['samples'],'qwen3vl_atomic')
        self.assertEqual(sum(c['available'] for c in calls),244)
        self.assertEqual(sum(not c['available'] for c in calls),6)
        self.assertEqual(len({c['sample_id'] for c in calls}),64)

    def test_extra_holistic_judges_cover_failed_atomic_images(self):
        for phase in ('qwen38_holistic','gemma4_holistic'):
            calls=plan(self.cohort['samples'],phase)
            self.assertEqual(len(calls),64)
            self.assertTrue(all(c['available'] for c in calls))

    def test_atomic_template_and_expected_no_preserved(self):
        row=dict(sample_id='fixture',atomic_available=True,questions=[dict(id='a01',question='Is a dog present?',answer='No')])
        call=plan([row],'qwen3vl_atomic')[0]
        self.assertEqual(call['text'],ATOMIC_ORIGINAL.format(question='Is a dog present?'))
        self.assertEqual(call['expected_answer'],'No')

    def test_smoke_is_fixed_prefix_not_favorable_filter(self):
        samples=self.cohort['samples'][:4]
        self.assertEqual(len(plan(samples,'qwen38_holistic')),4)
        self.assertEqual(list(PHASES),['qwen3vl_atomic','qwen38_holistic','gemma4_holistic'])


if __name__=='__main__':unittest.main()
