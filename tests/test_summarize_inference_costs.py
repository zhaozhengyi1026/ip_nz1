import json
import shutil
import unittest
from pathlib import Path

from scripts.summarize_inference_costs import summarize


class SummarizeInferenceCostsTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_summarize_inference_costs"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        holistic = {
            "model_id": "m", "revision": "r", "load_seconds": 1,
            "load_peak_memory_bytes": 2, "inference_peak_memory_bytes": 3,
            "results": [
                {"sample_id": "s1", "input_token_count": 10,
                 "generated_token_ids": [1], "inference_seconds": 0.5, "attempts": 1},
                {"sample_id": "s2", "input_token_count": 12,
                 "generated_token_ids": [1, 2], "inference_seconds": 0.7, "attempts": 1},
            ],
            "failures": [],
        }
        self.qwen = self.temp / "qwen.json"
        self.gemma = self.temp / "gemma.json"
        self.qwen.write_text(json.dumps(holistic), encoding="utf-8")
        self.gemma.write_text(json.dumps(holistic), encoding="utf-8")
        self.atomic = self.temp / "atomic.json"
        self.atomic.write_text(json.dumps({
            "model_id": "m", "revision": "r", "load_seconds": 1,
            "inference_peak_memory_bytes": 3, "failures": [],
            "results": [
                {"sample_id": "s1", "atomic_question_count": 2,
                 "atomic_failure_count": 0, "questions": [
                     {"input_token_count": 5, "generated_text": "Yes", "inference_seconds": 0.2},
                     {"input_token_count": 6, "generated_text": "No", "inference_seconds": 0.3},
                 ]},
                {"sample_id": "s2", "atomic_question_count": 0,
                 "atomic_failure_count": 1, "questions": []},
            ],
        }), encoding="utf-8")
        self.questions = self.temp / "questions.json"
        call = {"input_token_count": 7, "generated_token_count": 2, "inference_seconds": 0.4}
        self.questions.write_text(json.dumps({
            "model_id": "m", "revision": "r", "load_seconds": 1,
            "inference_peak_memory_bytes": 3,
            "records": [{
                "prompt_group": "p1", "claim_generation": call,
                "claim_repair_generations": [call], "question_generation": call,
            }],
            "failures": [{"prompt_group": "p2"}],
        }), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_reports_cost_layers_and_failure_timing_lower_bound(self):
        result = summarize(
            qwen_holistic_path=self.qwen, gemma_holistic_path=self.gemma,
            atomic_path=self.atomic, questions_path=self.questions,
        )
        self.assertFalse(result["human_labels_read"])
        self.assertEqual(result["atomic_scoring"]["completed_visual_calls"], 2)
        self.assertEqual(result["atomic_scoring"]["atomic_unavailable_rows"], 1)
        self.assertEqual(result["question_generation"]["measured_successful_generation_calls"], 3)
        self.assertTrue(result["question_generation"]["timing_is_lower_bound"])
        layers = result["selection_signal_cost_layers"]
        self.assertEqual(layers["two_holistic_baseline"]["completed_visual_calls"], 4)
        self.assertAlmostEqual(
            layers["atomic_increment_excluding_prompt_only_generation"]["visual_call_ratio_to_two_holistic_baseline"],
            0.5,
        )

    def test_rejects_result_count_mismatch(self):
        value = json.loads(self.atomic.read_text(encoding="utf-8"))
        value["results"].pop()
        self.atomic.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "different result-row counts"):
            summarize(
                qwen_holistic_path=self.qwen, gemma_holistic_path=self.gemma,
                atomic_path=self.atomic, questions_path=self.questions,
            )


if __name__ == "__main__":
    unittest.main()
