import unittest
from scripts.summarize_resource_runtime_inventory import summarize


class RuntimeInventoryTests(unittest.TestCase):
    def fixture(self, row):
        return dict(results=[row], failures=[], load_seconds=2., inference_peak_memory_bytes=100)

    def test_atomic_tokens_not_inferred_from_text(self):
        question = dict(generated_text='Yes', yes_no_total_probability_mass=1.,
                        input_token_count=10, inference_seconds=.1)
        result = summarize(self.fixture(dict(questions=[question])))
        self.assertEqual(result['generated_tokens'], '')
        self.assertEqual(result['visual_calls'], 1)
        self.assertEqual(result['unavailable_images'], 0)

    def test_holistic_generated_ids_counted(self):
        result = summarize(self.fixture(dict(generated_token_ids=[1, 2], input_token_count=10, inference_seconds=.1)))
        self.assertEqual(result['generated_tokens'], 2)
        self.assertEqual(result['generated_token_status'], 'measured')
