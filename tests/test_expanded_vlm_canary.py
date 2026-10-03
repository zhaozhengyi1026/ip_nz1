"""Static safety checks for the submitted canary, without GPU imports."""
import ast
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ExpandedCanarySafetyTests(unittest.TestCase):
    def test_source_compiles_without_importing_gpu_dependencies(self):
        source = (ROOT / 'scripts/run_expanded_vlm_canary.py').read_text(encoding='utf-8')
        ast.parse(source)
        compile(source, 'canary', 'exec')

    def test_revision_and_development_selection_are_explicit(self):
        source = (ROOT / 'scripts/run_expanded_vlm_canary.py').read_text(encoding='utf-8')
        self.assertIn('4d7ae4984b7db7de8f8457170b3f1a419ee76d52', source)
        self.assertIn("r['split'] == 'replacement_development'", source)
        self.assertIn("key=lambda r: r['sample_id'])[:args.sample_count]", source)
        self.assertIn('enable_thinking=False', source)
        self.assertIn('evalmuse_replacement_development_400_manifest.csv', source)
        self.assertLess(source.index('if not path.is_file()'), source.index('AutoProcessor.from_pretrained'))
        self.assertNotIn('trust_remote_code=True', source)
        self.assertNotIn('hidden_labels', source)

    def test_no_overwrite_and_bounded_job(self):
        source = (ROOT / 'scripts/run_expanded_vlm_canary.py').read_text(encoding='utf-8')
        self.assertIn('exist_ok=False', source)
        batch = (ROOT / 'superpod/expanded_gemma4_canary.sbatch').read_text(encoding='utf-8')
        self.assertIn('--gpus-per-node=1', batch)
        self.assertIn('--time=01:00:00', batch)
        self.assertNotIn('--mem=', batch)


if __name__ == '__main__':
    unittest.main()
