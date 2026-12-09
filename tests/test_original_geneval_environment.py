"""CPU-only probe parsing tests, never install packages or run a GPU."""
import unittest
from unittest.mock import patch
from scripts import probe_original_geneval_environment as probe
from scripts import run_original_geneval_runtime_probe as runtime


class EnvironmentProbeTests(unittest.TestCase):
    def test_AST_ignores_comments_but_detects_body_change(self):
        a='def a(x):\n return x+1\n'
        b='# comment\ndef a(x):\n    return x+1\n'
        c='def a(x):\n return x+2\n'
        self.assertEqual(probe.definitions(a,['a']),probe.definitions(b,['a']))
        self.assertNotEqual(probe.definitions(a,['a']),probe.definitions(c,['a']))

    def test_missing_helper_rejected(self):
        with self.assertRaises(ValueError):
            probe.definitions('x=1',['a'])

    def test_official_index_mirror_hash_parsed(self):
        content=('<a href="https://download-r2.pytorch.org/whl/cu118/example%2Bcu118.whl#sha256='+'a'*64+'">wheel</a>').encode()
        with patch.object(probe,'fetch',return_value=content):
            record=probe.wheel_record('unused','example+cu118.whl')
        self.assertEqual(record['sha256'],'a'*64)
        self.assertNotIn('#',record['url'])

    def test_wheel_missing_hash_or_unknown_host_rejected(self):
        for url in ['https://untrusted.example/x.whl#sha256=abc','https://download.pytorch.org/x.whl']:
            with patch.object(probe,'fetch',return_value=('<a href="'+url+'">x</a>').encode()):
                with self.assertRaises(ValueError):
                    probe.wheel_record('unused','x.whl')

    def test_immutable_install_URLs_require_real_sha256(self):
        record={'url':'https://download.pytorch.org/x.whl','sha256':'a'*64}
        document={'wheel_targets':{'torch':record.copy(),'torchvision':record.copy()}}
        self.assertTrue(all('#sha256=' in u for u in runtime.immutable_wheel_urls(document)))
        document['wheel_targets']['torch']['sha256']='missing'
        with self.assertRaises(ValueError):
            runtime.immutable_wheel_urls(document)

    def test_install_cannot_modify_active_inference_env(self):
        with patch.object(runtime.sys,'prefix','/scratch/existing-inference-env'),patch.object(runtime.subprocess,'run') as mocked:
            with self.assertRaisesRegex(ValueError,'fresh project'):
                runtime.install({},None,None)
            mocked.assert_not_called()


if __name__=='__main__':
    unittest.main()
