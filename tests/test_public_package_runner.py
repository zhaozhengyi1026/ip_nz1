import importlib.util
from pathlib import Path
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1]
SPEC=importlib.util.spec_from_file_location('public_runner',ROOT/'scripts/verify_public_package.py')
CHECKER=importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class PublicRunnerTest(unittest.TestCase):
    def test_named_checks_only(self):
        calls=[]
        def runner(command,**kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=0,stdout='ok',stderr='')
        result=CHECKER.run_checks(ROOT,'python',{},runner)
        self.assertTrue(result['scoped_checks_passed'])
        self.assertEqual(len(calls),len(CHECKER.CHECKS))
        for required in ('check_manuscript_genai_numbers.py','check_manuscript_fresh_numbers.py','check_review_delivery.py'):
            self.assertIn(str(ROOT/'scripts'/required),[call[-1] for call in calls])
        self.assertFalse(result['project_goal_complete'])
        self.assertFalse(result['all_manuscript_numbers_verified'])

    def test_fail_fast_preserves_diagnostics(self):
        calls=[]
        def runner(command,**kwargs):
            calls.append(command)
            return SimpleNamespace(returncode=1,stdout='partial',stderr='actual error')
        result=CHECKER.run_checks(ROOT,'python',{},runner)
        self.assertFalse(result['scoped_checks_passed'])
        self.assertEqual(len(calls),1)
        self.assertEqual(result['results'][0]['stderr'],'actual error')


if __name__=='__main__':
    unittest.main()
