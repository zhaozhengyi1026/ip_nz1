"""Synthetic-only statistical/parser tests. No human labels or claims of efficacy."""
import json
import math
from pathlib import Path
import random
import sys
import unittest
import uuid
from unittest.mock import patch

from scripts import analyze_geneval2_human_alignment as analysis


class StatisticalTests(unittest.TestCase):
    def test_perfect_reverse_and_ties(self):
        self.assertEqual(analysis.auc([0, 1], [.1, .9]), 1)
        self.assertEqual(analysis.auc([0, 1], [.9, .1]), 0)
        self.assertEqual(analysis.auc([0, 1], [.5, .5]), .5)
        self.assertEqual(analysis.auc([0, 0, 1, 1], [0, 1, 0, 1]), .5)

    def test_matches_independent_pairwise_definition(self):
        rng = random.Random(42)
        for _ in range(50):
            labels = [0, 1]+[rng.randrange(2) for _ in range(18)]
            scores = [rng.randrange(4) for _ in labels]
            comparisons = [float(p > n)+.5*float(p == n) for p, y in zip(scores, labels) if y == 1
                           for n, z in zip(scores, labels) if z == 0]
            self.assertAlmostEqual(analysis.auc(labels, scores), sum(comparisons)/len(comparisons))

    def test_missing_class_is_undefined_not_zero(self):
        self.assertIsNone(analysis.auc([], []))
        self.assertIsNone(analysis.auc([1, 1], [.2, .8]))

    def test_invalid_auc_inputs_rejected(self):
        for labels, scores in [([0], []), ([2, 0], [.1, .2]), ([0, 1], [.1, math.nan]), ([0, 1], [.1, True])]:
            with self.assertRaises(ValueError):
                analysis.auc(labels, scores)

    def test_percentile_interpolation(self):
        self.assertEqual(analysis.percentile([0, 10], .25), 2.5)

    def test_prompt_bootstrap_keeps_both_generators_and_same_draws(self):
        rows = []
        for prompt in ('p1', 'p2'):
            for label in (0, 1):
                rows.append({'prompt_id': prompt, 'label': label,
                             'scores': dict(vqascore=label, tifa=.5, soft_tifa_am=.5, soft_tifa_gm=1-label)})
        result = analysis.cluster_bootstrap(rows, resamples=50, min_valid=20)
        self.assertEqual(result['valid_replicates'], 50)
        self.assertEqual(result['single_class_replicates'], 0)
        self.assertEqual(result['intervals_95_percentile']['soft_tifa_gm_minus_vqascore'], [-1, -1])
        self.assertEqual(result, analysis.cluster_bootstrap(rows, resamples=50, min_valid=20))

    def test_invalid_bootstrap_draws_visible(self):
        row = {'prompt_id': 'p1', 'label': 1, 'scores': dict.fromkeys(analysis.METHODS, .5)}
        result = analysis.cluster_bootstrap([row], resamples=20, min_valid=10)
        self.assertEqual(result['single_class_replicates'], 20)
        self.assertIsNone(result['intervals_95_percentile']['soft_tifa_gm_minus_vqascore'])

    def test_consensus_primary_and_logical_sensitivity_not_mixed(self):
        result = analysis.consensus([['no', 'uncertain'], ['no', 'yes']], 2)
        self.assertIsNone(result['primary'])
        self.assertEqual(result['logical_all_sensitivity'], 0)
        self.assertEqual(result['atoms'], [0, None])

    def test_conflict_and_uncertainty_are_not_false(self):
        self.assertIsNone(analysis.consensus([['yes'], ['no']], 1)['primary'])
        self.assertIsNone(analysis.consensus([['uncertain'], ['yes']], 1)['logical_all_sensitivity'])
        self.assertEqual(analysis.consensus([['yes'], ['yes']], 1)['primary'], 1)

    def test_empty_condition_list_rejected(self):
        with self.assertRaises(ValueError):
            analysis.consensus([[]], 0)

    def test_agreement_constant_marginals_and_disagreement(self):
        self.assertIsNone(analysis.agreement(['yes'], ['yes'])['cohen_kappa'])
        self.assertEqual(analysis.agreement(['yes', 'no'], ['no', 'yes'])['cohen_kappa'], -1)
        self.assertEqual(analysis.agreement(['uncertain'], ['yes'])['definite_pairs'], 0)


class ReviewParserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root = Path('Temp/runs/20261019')/('geneval2-alignment-synthetic-tests-'+uuid.uuid4().hex)
        cls.root.mkdir(parents=True, exist_ok=False)

    def setUp(self):
        self.case = self.root/uuid.uuid4().hex
        self.case.mkdir()
        self.panel = [{'prompt_id': f'p{i}', 'vqa_list': [['Is it red?', 'Yes']]} for i in range(2)]
        self.panel_path = self.case/'panel.json'
        self.panel_path.write_text(json.dumps(self.panel), encoding='utf-8')
        self.machine = {}
        self.items = []
        self.answers = {}
        for i in range(4):
            sample = f'synthetic-s{i}'
            prompt = f'p{i//2}'
            label = int(i in (0, 3))
            sha = analysis.digest({'synthetic_image': i})
            self.items.append({'item_id': f'blind-{i}', 'sample_id': sample, 'prompt_id': prompt, 'image_sha256': sha})
            self.machine[sample] = {'sample_id': sample, 'prompt_id': prompt, 'generator': f'synthetic-generator-{i%2}',
                                    'image_sha256': sha, 'skills': ['attribute'], 'soft_atoms': [.9 if label else .1],
                                    'hard_atoms': [label], 'panel_sha256': analysis.file_hash(self.panel_path),
                                    'queries': [{'text': 'Is it red? Answer in one word.', 'aliases': ['Yes', 'yes', ' yes', ' Yes']}],
                                    'evidence_sha256': analysis.digest({'synthetic_record': i}),
                                    'single_token_scores': dict.fromkeys(analysis.METHODS, .9 if label else .1),
                                    'scores': dict.fromkeys(analysis.METHODS, .9 if label else .1)}
            self.answers[f'blind-{i}'] = {'item_id': f'blind-{i}', 'image_sha256': sha, 'judgment_locked': True,
                                         'atom_answers': ['yes' if label else 'no'], 'holistic_answer': 'yes' if label else 'no'}
        self.identity_path = self.case/'identity.json'
        self.identity_path.write_text(json.dumps({'schema_version': 1, 'panel_sha256': analysis.file_hash(self.panel_path),
                                                 'items': self.items}), encoding='utf-8')
        self.paths = []
        for name in ('synthetic-A', 'synthetic-B'):
            path = self.case/(name+'.json')
            path.write_text(json.dumps({'schema_version': 1, 'data_origin': 'synthetic_test', 'blind': True,
                                        'review_set_sha256': analysis.file_hash(self.identity_path), 'reviewer_id': name,
                                        'reviews': list(self.answers.values())}), encoding='utf-8')
            self.paths.append(path)

    def load(self, **kwargs):
        return analysis.load_reviews(self.paths, self.identity_path, self.panel_path, self.machine, **kwargs)

    def change(self, fn):
        value = json.loads(self.paths[0].read_text(encoding='utf-8'))
        fn(value)
        self.paths[0].write_text(json.dumps(value), encoding='utf-8')

    def test_synthetic_default_rejected(self):
        with self.assertRaisesRegex(ValueError, 'human review required'):
            self.load()

    def test_valid_synthetic_parser_and_analysis(self):
        items, reviews, origin = self.load(allow_synthetic=True)
        report = analysis.analyze(self.machine, items, reviews, resamples=30, min_valid=10)
        self.assertEqual(origin, 'synthetic_test')
        self.assertEqual(report['primary_pooled']['images'], 4)
        self.assertEqual(report['primary_pooled']['auroc']['soft_tifa_gm'], 1)
        self.assertEqual(report['reviewer_count'], 2)
        self.assertTrue(report['pilot_exploratory_not_confirmatory'])
        self.assertEqual(report['single_token_sensitivity_pooled_same_primary_reference']['images'], 4)

    def test_reference_image_hash_mismatch_rejected(self):
        self.change(lambda x: x['reviews'][0].update(image_sha256='wrong'))
        with self.assertRaisesRegex(ValueError, 'image mismatch'):
            self.load(allow_synthetic=True)

    def test_blinding_missing_rejected(self):
        self.change(lambda x: x.update(blind=False))
        with self.assertRaisesRegex(ValueError, 'blinding'):
            self.load(allow_synthetic=True)

    def test_duplicate_reviewer_and_item_rejected(self):
        self.change(lambda x: x['reviews'].append(x['reviews'][0]))
        with self.assertRaisesRegex(ValueError, 'duplicate reviewed'):
            self.load(allow_synthetic=True)

    def test_duplicate_reviewer_file_rejected(self):
        with self.assertRaisesRegex(ValueError, 'unique'):
            analysis.load_reviews([self.paths[0], self.paths[0]], self.identity_path, self.panel_path, self.machine, allow_synthetic=True)

    def test_question_content_not_just_count_checked(self):
        self.machine['synthetic-s0']['queries'][0]['text'] = 'Different condition'
        with self.assertRaisesRegex(ValueError, 'machine questions differ'):
            self.load(allow_synthetic=True)

    def test_locked_answer_count_checked(self):
        self.change(lambda x: x['reviews'][0].update(atom_answers=[]))
        with self.assertRaisesRegex(ValueError, 'answer count'):
            self.load(allow_synthetic=True)

    def test_partial_coverage_requires_explicit_override(self):
        items, reviews, _ = self.load(allow_synthetic=True)
        del reviews['synthetic-A']['blind-0']
        with self.assertRaisesRegex(ValueError, 'incomplete review coverage'):
            analysis.analyze(self.machine, items, reviews)
        report = analysis.analyze(self.machine, items, reviews, resamples=30, min_valid=10, allow_incomplete=True)
        self.assertEqual(report['primary_pooled']['images'], 3)
        self.assertEqual(report['coverage']['synthetic-A']['missing'], 1)

    def test_single_reviewer_is_explicitly_exploratory(self):
        items, reviews, _ = self.load(allow_synthetic=True)
        reviews.pop('synthetic-B')
        with self.assertRaisesRegex(ValueError, 'at least two'):
            analysis.analyze(self.machine, items, reviews)
        report = analysis.analyze(self.machine, items, reviews, resamples=30, min_valid=10, allow_single=True)
        self.assertTrue(report['single_reviewer_exploratory'])

    def test_uncertainty_excludes_identical_pool_for_all_methods(self):
        items, reviews, _ = self.load(allow_synthetic=True)
        reviews['synthetic-A']['blind-0']['atom_answers'] = ['uncertain']
        report = analysis.analyze(self.machine, items, reviews, resamples=30, min_valid=10)
        self.assertEqual(report['primary_pooled']['images'], 3)
        self.assertEqual(report['images_excluded_for_disagreement_or_uncertainty'], 1)
        self.assertEqual(report['reference_coverage_by_generator']['synthetic-generator-0']['unresolved'], 1)

    def test_cli_output_cannot_be_mistaken_for_human_result(self):
        output = self.case/'synthetic-analysis.json'
        cli = ['analysis', '--scoring', 'synthetic-mocked-only', '--reviews', *map(str, self.paths),
               '--identity-map', str(self.identity_path), '--panel', str(self.panel_path), '--output', str(output),
               '--allow-synthetic', '--resamples', '30', '--min-valid', '10']
        with patch.object(sys, 'argv', cli), patch.object(analysis, 'load_scores', return_value=self.machine):
            analysis.main()
        result = json.loads(output.read_text(encoding='utf-8'))
        self.assertEqual(result['kind'], 'synthetic_test_only')
        self.assertEqual(result['data_origin'], 'synthetic_test')
        with patch.object(sys, 'argv', cli), patch.object(analysis, 'load_scores', return_value=self.machine):
            with self.assertRaises(FileExistsError):
                analysis.main()

    def test_single_token_analysis_does_not_redefine_official_scores(self):
        items, reviews, _ = self.load(allow_synthetic=True)
        for row in self.machine.values():
            row['single_token_scores']['soft_tifa_gm'] = 1-row['scores']['soft_tifa_gm']
        report = analysis.analyze(self.machine, items, reviews, resamples=30, min_valid=10)
        self.assertEqual(report['primary_pooled']['auroc']['soft_tifa_gm'], 1)
        self.assertEqual(report['single_token_sensitivity_pooled_same_primary_reference']['auroc']['soft_tifa_gm'], 0)


if __name__ == '__main__':
    unittest.main()
