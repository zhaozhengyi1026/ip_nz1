import copy
import unittest
from scripts.check_extraction_robustness_canary import validate
from scripts.atomic_claims import validate_claims, validate_questions, source_coverage


class ExtractionReceiptTests(unittest.TestCase):
    def setUp(self):
        self.freeze = dict(model='model',revision='revision',variants={'a':{},'b':{}})
        self.receipt = dict(model='model',revision='revision',prompt_groups=list('abcdefgh'),
                            human_labels_read=False,image_inputs_read=False)
        prompt = 'a cat'
        claims = validate_claims(prompt,{'claims':[dict(id='c01',source_text='cat',
            claim='A cat is present',answer='Yes',type='object',visually_verifiable=True,invalid_reason='')]})
        questions = validate_questions({'questions':[dict(claim_id='c01',question='Is a cat present?')]},claims)
        result = dict(claims=claims,questions=questions,source_coverage=source_coverage(prompt,claims))
        self.rows = [dict(variant=v,prompt_group=g,prompt=prompt,success=True,
                         attempt_seconds=1.,result=copy.deepcopy(result))
                     for v in self.freeze['variants'] for g in self.receipt['prompt_groups']]
        self.generations = [dict(variant=r['variant'],prompt_group=r['prompt_group'],
            raw_generation='{}',input_token_count=20,generated_token_count=10,inference_seconds=.5)
            for r in self.rows]

    def test_complete_structural_result_not_semantic_certificate(self):
        report = validate(self.receipt,self.rows,self.generations,self.freeze)
        self.assertEqual(report['successful_attempts'],16)
        self.assertFalse(report['semantic_correctness_certified'])

    def test_rejects_missing_attempt(self):
        with self.assertRaises(ValueError): validate(self.receipt,self.rows[:-1],self.generations,self.freeze)

    def test_frozen_sixteen_group_scope(self):
        self.freeze['development_group_count']=16
        self.receipt['prompt_groups']+=list('ijklmnop')
        extra=[]
        for variant in self.freeze['variants']:
            for group in 'ijklmnop':
                row=copy.deepcopy(self.rows[0]);row.update(variant=variant,prompt_group=group)
                extra.append(row)
                generation=copy.deepcopy(self.generations[0]);generation.update(variant=variant,prompt_group=group)
                self.generations.append(generation)
        self.rows+=extra
        self.assertEqual(validate(self.receipt,self.rows,self.generations,self.freeze)['completed_attempts'],32)

    def test_rejects_missing_success_trace(self):
        with self.assertRaises(ValueError): validate(self.receipt,self.rows,self.generations[:-1],self.freeze)

    def test_rejects_corrupt_question_metadata(self):
        self.rows[0]['result']['questions'][0]['answer'] = 'No'
        with self.assertRaises(ValueError): validate(self.receipt,self.rows,self.generations,self.freeze)

    def test_failure_is_retained_and_counted(self):
        self.rows[0].update(success=False,error='malformed JSON')
        report = validate(self.receipt,self.rows,self.generations,self.freeze)
        self.assertEqual(report['successful_attempts'],15)

    def test_rejects_invalid_timing_and_label_access(self):
        self.generations[0]['inference_seconds'] = float('nan')
        with self.assertRaises(ValueError): validate(self.receipt,self.rows,self.generations,self.freeze)
        self.generations[0]['inference_seconds'] = .5
        self.receipt['human_labels_read'] = True
        with self.assertRaises(ValueError): validate(self.receipt,self.rows,self.generations,self.freeze)


if __name__ == '__main__': unittest.main()
