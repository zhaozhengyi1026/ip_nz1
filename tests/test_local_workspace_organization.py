import sys
import tempfile
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from inventory_local_workspace import classify,scan
from check_workspace_layout import problems


class OrganizationTest(unittest.TestCase):
    def test_new_and_legacy_classification(self):
        self.assertEqual(classify('Temp/runs/20261004/task/file.txt'),'temp_runs')
        self.assertEqual(classify('Temp/old-run/file.json'),'legacy_temp_preserved')
        self.assertEqual(classify('data/human_reviews/incoming/a.csv'),'private_data')

    def test_metadata_scan_and_root_check(self):
        parent=Path(__file__).resolve().parents[1]/'Temp/runs/20261004/organization-tests'
        parent.mkdir(parents=True,exist_ok=True)
        with tempfile.TemporaryDirectory(dir=parent) as task:
            root=Path(task)
            # Fixture creation is isolated under workspace Temp, never C:.
            for name in ('AGENTS.md','README.md'):(root/name).touch()
            (root/'docs').mkdir()
            for name in ('local_file_rules.md','local_workspace_index.md'):(root/'docs'/name).touch()
            self.assertEqual(problems(root),[])
            (root/'random.csv').touch()
            self.assertIn('unexpected root entry: random.csv',problems(root))
            records,errors=scan(root,root/'excluded')
            self.assertEqual(errors,[]);self.assertEqual(len(records),5)
            self.assertTrue(all(r['bytes']==0 for r in records))
