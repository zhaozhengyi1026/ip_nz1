import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from scripts import run_atomic_smoke
from scripts.run_atomic_smoke import load_question_artifact


class AtomicScoringLoaderTests(unittest.TestCase):
    def test_model_families_preserve_exact_loading_parameters(self):
        for model_id, expected in (
            ("Qwen/Qwen3-VL-8B-Instruct", "qwen"),
            ("google/gemma-3-12b-it", "gemma"),
        ):
            with self.subTest(model_id=model_id):
                qwen, gemma = Mock(), Mock()
                dtype = object()
                with patch.multiple(
                    run_atomic_smoke, create=True,
                    torch=SimpleNamespace(bfloat16=dtype),
                    Qwen3VLForConditionalGeneration=qwen,
                    Gemma3ForConditionalGeneration=gemma,
                ):
                    result = run_atomic_smoke.load_model(model_id, "frozen-revision")
                selected, other = (qwen, gemma) if expected == "qwen" else (gemma, qwen)
                selected.from_pretrained.assert_called_once_with(
                    model_id, revision="frozen-revision", dtype=dtype, device_map="cuda:0"
                )
                other.from_pretrained.assert_not_called()
                self.assertIs(result, selected.from_pretrained.return_value.eval.return_value)

    def test_unsupported_model_is_rejected_before_loading(self):
        with self.assertRaisesRegex(ValueError, "unsupported model family"):
            run_atomic_smoke.load_model("unknown/model", "revision")

    def write_artifact(self, artifact):
        Path("Temp").mkdir(exist_ok=True)
        directory = tempfile.TemporaryDirectory(dir="Temp")
        self.addCleanup(directory.cleanup)
        path = Path(directory.name) / "questions.json"
        path.write_text(json.dumps(artifact), encoding="utf-8")
        return path

    def test_loads_schema9_records_and_failures(self):
        path = self.write_artifact(
            {
                "schema_version": 9,
                "records": [{"prompt_group": "g1"}],
                "failures": [{"prompt_group": "g2"}],
            }
        )
        records, failures = load_question_artifact(path)
        self.assertEqual(set(records), {"g1"})
        self.assertEqual(set(failures), {"g2"})

    def test_keeps_legacy_schema1_smoke_compatible(self):
        path = self.write_artifact(
            {"schema_version": 1, "records": [{"prompt_group": "g1"}], "failures": []}
        )
        records, failures = load_question_artifact(path)
        self.assertEqual(set(records), {"g1"})
        self.assertFalse(failures)

    def test_rejects_group_in_both_sections(self):
        path = self.write_artifact(
            {
                "schema_version": 9,
                "records": [{"prompt_group": "g1"}],
                "failures": [{"prompt_group": "g1"}],
            }
        )
        with self.assertRaisesRegex(ValueError, "duplicate prompt_group"):
            load_question_artifact(path)


if __name__ == "__main__":
    unittest.main()
