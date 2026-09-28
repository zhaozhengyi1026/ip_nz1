import json
import shutil
import unittest
from pathlib import Path

from scripts.validate_atomic_question_job_output import validate


class ValidateAtomicQuestionJobOutputTests(unittest.TestCase):
    def setUp(self):
        root = Path(__file__).resolve().parents[1]
        self.temp = root / "Temp" / "test_validate_atomic_question_job_output"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.manifest = self.temp / "manifest.csv"
        self.manifest.write_text(
            "sample_id,prompt_group,prompt\n"
            "s0,p0,zero\ns1,p1,one\ns2,p1,one\ns3,p2,two\n",
            encoding="utf-8",
        )
        self.artifact = self.temp / "artifact.json"
        self.artifact.write_text(json.dumps({
            "schema_version": 9,
            "records": [{"prompt_group": "p1", "prompt": "one"}],
            "failures": [{"prompt_group": "p2", "prompt": "two"}],
        }), encoding="utf-8")

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_accepts_exact_deduplicated_slice_with_failures(self):
        result = validate(self.manifest, self.artifact, offset=1, limit=2)
        self.assertTrue(result["valid"])
        self.assertEqual(result["expected_prompt_groups"], 2)
        self.assertEqual(result["failures"], 1)
        self.assertFalse(result["human_labels_read"])

    def test_rejects_missing_group(self):
        value = json.loads(self.artifact.read_text(encoding="utf-8"))
        value["failures"] = []
        self.artifact.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "coverage mismatch"):
            validate(self.manifest, self.artifact, offset=1, limit=2)

    def test_rejects_conflicting_duplicate_manifest_prompt(self):
        self.manifest.write_text(
            self.manifest.read_text(encoding="utf-8").replace("s2,p1,one", "s2,p1,changed"),
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "conflicting prompt"):
            validate(self.manifest, self.artifact, offset=1, limit=2)


if __name__ == "__main__":
    unittest.main()
