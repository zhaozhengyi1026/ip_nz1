import json
import tempfile
import unittest
from pathlib import Path

from scripts.run_atomic_smoke import load_question_artifact


class AtomicScoringLoaderTests(unittest.TestCase):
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
