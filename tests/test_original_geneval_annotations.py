import unittest
import csv
from pathlib import Path
import uuid
from scripts.audit_original_geneval_annotations import reconstruct_known_splits, audit_prompt_pairing


class HistoricalAnnotationReconstructionTests(unittest.TestCase):
    def fixture(self):
        columns = [f'column-{i}' for i in range(22)]
        columns[16] = 'Answer.task-objects'
        first = ['source']*16+['1.synthetic object']
        second = ['2.synthetic object', '', '', '4', '', '']
        return columns, first, second

    def test_literal_newline_and_existing_quality_preserved(self):
        columns, first, second = self.fixture()
        rows, log = reconstruct_known_splits(columns, [first, second])
        self.assertEqual(rows[0][16], '1.synthetic object\n2.synthetic object')
        self.assertEqual(rows[0][19], '4')
        self.assertEqual(log[0]['source_record_numbers_1based'], [1, 2])

    def test_unknown_shape_not_guessed(self):
        columns, first, second = self.fixture()
        second[0] = 'not the known continuation'
        with self.assertRaisesRegex(ValueError, 'unrecognized'):
            reconstruct_known_splits(columns, [first, second])

    def test_invalid_quality_not_invented(self):
        columns, first, second = self.fixture()
        second[3] = ''
        with self.assertRaisesRegex(ValueError, 'schema/scale'):
            reconstruct_known_splits(columns, [first, second])

    def test_already_well_formed_rows_unchanged(self):
        columns, first, second = self.fixture()
        row = first[:16]+['unchanged']+second[1:]
        rows, log = reconstruct_known_splits(columns, [row])
        self.assertEqual(rows, [row])
        self.assertFalse(log)


class HistoricalPromptPairingTests(unittest.TestCase):
    def setUp(self):
        self.root = Path('Temp/runs/20261019')/('geneval-pairing-synthetic-tests-'+uuid.uuid4().hex)
        (self.root/'annotations').mkdir(parents=True, exist_ok=False)

    def write(self, source, rows):
        with (self.root/'annotations'/('annotations_'+source+'.csv')).open('x', encoding='utf-8', newline='') as stream:
            writer = csv.writer(stream)
            writer.writerow(['Input.prompt_id', 'Input.image_id', 'Input.image_url', 'Input.caption'])
            writer.writerows(rows)

    def test_same_prompt_set_ignores_reviewer_row_multiplicity(self):
        self.write('a', [['0','0','synthetic-a','a red cube']]*5)
        self.write('b', [['0','0','synthetic-b','a red cube']]*3)
        report = audit_prompt_pairing(self.root)
        self.assertTrue(report['all_prompt_pools_identical'])
        self.assertEqual(report['common_prompt_count'], 1)
        self.assertEqual(report['by_source']['annotations_a.csv']['prompt_image_pairs'], 1)

    def test_equal_counts_do_not_imply_same_set(self):
        self.write('a', [['0','0','synthetic-a','a red cube']])
        self.write('b', [['1','0','synthetic-b','a blue cube']])
        report = audit_prompt_pairing(self.root)
        self.assertFalse(report['all_prompt_pools_identical'])
        self.assertEqual(report['common_prompt_count'], 0)
        self.assertEqual(report['pairwise'][0]['left_only_prompt_ids'], ['0'])

    def test_caption_mismatch_same_id_reported(self):
        self.write('a', [['0','0','synthetic-a','a red cube']])
        self.write('b', [['0','0','synthetic-b','a blue cube']])
        report = audit_prompt_pairing(self.root)
        self.assertFalse(report['all_prompt_pools_identical'])
        self.assertEqual(report['pairwise'][0]['caption_mismatch_prompt_ids'], ['0'])

    def test_image_identity_conflicts_not_hidden_by_same_prompt(self):
        self.write('a', [['0','0','synthetic-a','a red cube'],['0','0','synthetic-a2','a red cube']])
        self.write('b', [['0','0','synthetic-b','a red cube']])
        self.assertEqual(audit_prompt_pairing(self.root)['by_source']['annotations_a.csv']['image_identity_conflict_count'], 1)
