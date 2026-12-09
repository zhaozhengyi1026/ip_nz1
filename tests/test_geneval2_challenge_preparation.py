import copy
from datetime import datetime
import json
from pathlib import Path
import unittest
import uuid
from scripts.design_geneval2_challenge_candidates import build_candidates
from scripts.prepare_geneval2_challenge import prepare,validate_panel
from scripts.run_geneval2_scores import make_tasks
from scripts.build_geneval2_blind_review import translations_for

class ChallengePreparationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.root=Path('Temp/runs')/datetime.now().strftime('%Y%m%d')/('challenge-prep-synthetic-'+uuid.uuid4().hex)
        cls.root.mkdir(parents=True)
    def setUp(self):
        self.case=self.root/uuid.uuid4().hex;self.case.mkdir()
        self.candidate=self.case/'candidates.json';self.candidate.write_text(json.dumps(build_candidates()),encoding='utf-8')
        self.freeze=self.case/'base.json';self.freeze.write_text(json.dumps({'models':{'synthetic':{'revision':'x'}},'panel_sha256':'old'}),encoding='utf-8')
        self.output=self.case/'prepared';prepare(self.candidate,self.freeze,self.output)
        self.panel=json.loads((self.output/'development-panel.json').read_text(encoding='utf-8'))
    def test_paired_seeds_do_not_alias_different_pairs(self):
        pairs={}
        for r in self.panel:pairs.setdefault(r['pair_id'],set()).add(r['paired_seed'])
        self.assertTrue(all(len(v)==1 for v in pairs.values()))
        self.assertEqual(len({next(iter(v)) for v in pairs.values()}),len(pairs))
    def test_all_panels_and_bilingual_questions_are_bound(self):
        for name,n in [('canary',2),('development',14),('reserved_objects',14)]:
            panel=json.loads((self.output/(name+'-panel.json')).read_text(encoding='utf-8'))
            self.assertEqual(validate_panel(panel)['prompts'],n)
            translations_for(panel,self.output/(name+'-translations.json'))
    def test_new_low_atomicity_is_explicit_not_disguised_as_official(self):
        r=self.panel[0];self.assertEqual(r['atom_count'],2)
        (self.case/'fake.bin').write_bytes(b'synthetic')
        manifest=[{'sample_id':'s','prompt_id':r['prompt_id'],'generator':'synthetic','image_path':'fake.bin'}]
        self.assertEqual(len(make_tasks(self.panel,manifest,self.case)[0]['queries']),3)
        legacy=copy.deepcopy(self.panel);legacy[0].pop('panel_schema')
        with self.assertRaises(ValueError):make_tasks(legacy,manifest,self.case)
    def test_missing_pair_or_changed_seed_rejected(self):
        with self.assertRaises(ValueError):validate_panel(self.panel[1:])
        bad=copy.deepcopy(self.panel);bad[0]['paired_seed']+=1
        with self.assertRaises(ValueError):validate_panel(bad)
    def test_negative_contrast_probe_does_not_enter_yes_only_original_aliases(self):
        bad=copy.deepcopy(self.panel);bad[0]['vqa_list'][1][1]='No'
        with self.assertRaises(ValueError):validate_panel(bad)
    def test_freeze_and_output_cannot_overwrite(self):
        with self.assertRaises(FileExistsError):prepare(self.candidate,self.freeze,self.output)
        self.assertEqual(json.loads(self.freeze.read_text())['panel_sha256'],'old')

if __name__=='__main__':unittest.main()
