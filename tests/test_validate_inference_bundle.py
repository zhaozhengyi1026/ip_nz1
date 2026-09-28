import csv
import hashlib
import json
import tempfile
import unittest
from pathlib import Path

from scripts.validate_inference_bundle import validate_bundle


class InferenceBundleValidationTests(unittest.TestCase):
    def setUp(self):
        temp_root = Path("Temp")
        temp_root.mkdir(exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=temp_root)
        self.root = Path(self.temp.name)
        self.rows = [
            {"sample_id": "s1", "prompt_group": "g1", "prompt": "a cat", "generator": "m1", "img_path": "m1/g1.png"},
            {"sample_id": "s2", "prompt_group": "g2", "prompt": "a dog", "generator": "m2", "img_path": "m2/g2.png"},
        ]
        self.manifest = self.root / "manifest.csv"
        with self.manifest.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=self.rows[0])
            writer.writeheader(); writer.writerows(self.rows)
        self.questions = self._write("questions.json", {
            "schema_version": 9, "revision": "qr", "records": [{
                "prompt_group": "g1", "prompt": "a cat",
                "questions": [{"id": "a01", "question": "Is there a cat?", "answer": "Yes"}],
            }],
            "failures": [{"prompt_group": "g2", "prompt": "a dog", "error": "failed"}],
        })
        self.qwen = self._write("qwen.json", self._holistic("qrev"))
        self.gemma = self._write("gemma.json", self._holistic("grev"))
        self.atomic = self._write("atomic.json", self._atomic())

    def tearDown(self):
        self.temp.cleanup()

    def _write(self, name, value):
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def _holistic(self, revision):
        results = []
        for row in self.rows:
            results.append({**row, "normalized_yes_probability": .7, "yes_no_total_probability_mass": .9})
        return {
            "revision": revision, "results": results, "failures": [],
            "manifest_sha256": hashlib.sha256(self.manifest.read_bytes()).hexdigest(),
            "determinism_repeat": {"sample_id": "s1", "first_score": .7, "repeat_score": .7, "absolute_difference": 0, "same_generated_token_ids": True},
            "batch_consistency": {"batch_size": 2, "scores": [
                {"sample_id": "s1", "normalized_yes_probability": .7, "single_score": .7, "absolute_difference": 0},
                {"sample_id": "s2", "normalized_yes_probability": .7, "single_score": .7, "absolute_difference": 0},
            ], "maximum_absolute_difference": 0},
        }

    def _atomic(self):
        scored = {
            **self.rows[0], "coverage_pass": True, "atomic_question_count": 1,
            "atomic_invalid_count": 0, "atomic_failure_count": 0, "atomic_mean_raw": .8,
            "atomic_min_raw": .8, "questions": [{"id": "a01", "question": "Is there a cat?", "answer": "Yes",
            "normalized_yes_probability": .8,
            "normalized_no_probability": .2, "yes_no_total_probability_mass": .95,
            "expected_answer_probability": .8}],
        }
        failed = {
            **self.rows[1], "coverage_pass": False, "atomic_question_count": 0,
            "atomic_invalid_count": 0, "atomic_failure_count": 1, "atomic_mean_raw": None,
            "atomic_min_raw": None, "questions": [],
        }
        return {
            "revision": "arev",
            "question_artifact": str(self.questions),
            "question_artifact_sha256": hashlib.sha256(self.questions.read_bytes()).hexdigest(),
            "manifest_sha256": hashlib.sha256(self.manifest.read_bytes()).hexdigest(),
            "results": [scored, failed],
            "failures": [],
        }

    def _validate(self):
        sha = hashlib.sha256(self.questions.read_bytes()).hexdigest()
        return validate_bundle(
            self.manifest, self.qwen, self.gemma, self.atomic, self.questions,
            expected_rows=2, expected_qwen_revision="qrev", expected_gemma_revision="grev",
            expected_atomic_revision="arev", expected_question_revision="qr",
            expected_question_sha256=sha,
            expected_question_records=1, expected_question_failures=1,
        )

    def test_valid_bundle_with_question_generation_failure(self):
        report = self._validate()
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["question_records"], 1)
        self.assertEqual(report["question_generation_failures"], 1)
        self.assertFalse(report["human_labels_read"])

    def test_accepts_explicit_unavailability_for_empty_frozen_question_set(self):
        questions = json.loads(self.questions.read_text())
        questions["records"][0]["questions"] = []
        self.questions.write_text(json.dumps(questions))
        atomic = json.loads(self.atomic.read_text())
        row = atomic["results"][0]
        row.update({
            "atomic_question_count": 0, "atomic_failure_count": 1,
            "atomic_mean_raw": None, "atomic_min_raw": None, "questions": [],
            "atomic_unavailability_reason": "no_valid_frozen_questions",
        })
        atomic["question_artifact_sha256"] = hashlib.sha256(self.questions.read_bytes()).hexdigest()
        self.atomic.write_text(json.dumps(atomic))
        report = self._validate()
        self.assertTrue(report["valid"], report["errors"])

    def test_accepts_multiple_images_for_one_prompt_group(self):
        with self.manifest.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        rows[1]["prompt_group"] = "g1"
        rows[1]["prompt"] = "a cat"
        with self.manifest.open("w", newline="", encoding="utf-8") as handle:
            writer = csv.DictWriter(handle, fieldnames=rows[0].keys())
            writer.writeheader(); writer.writerows(rows)
        manifest_sha = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        questions = json.loads(self.questions.read_text())
        questions["failures"] = []
        self.questions.write_text(json.dumps(questions))
        question_sha = hashlib.sha256(self.questions.read_bytes()).hexdigest()
        for path in (self.qwen, self.gemma):
            artifact = json.loads(path.read_text())
            artifact["manifest_sha256"] = manifest_sha
            artifact["results"][1]["prompt_group"] = "g1"
            artifact["results"][1]["prompt"] = "a cat"
            path.write_text(json.dumps(artifact))
        atomic = json.loads(self.atomic.read_text())
        atomic["manifest_sha256"] = manifest_sha
        atomic["question_artifact_sha256"] = question_sha
        atomic["results"][1].update({
            "prompt_group": "g1", "prompt": "a cat", "coverage_pass": True,
            "atomic_question_count": 1, "atomic_failure_count": 0,
            "atomic_mean_raw": .7, "atomic_min_raw": .7,
            "questions": [{
                "id": "a01", "question": "Is there a cat?", "answer": "Yes", "type": "object",
                "normalized_yes_probability": .7, "normalized_no_probability": .3,
                "yes_no_total_probability_mass": .9, "expected_answer_probability": .7,
            }],
        })
        self.atomic.write_text(json.dumps(atomic))
        report = validate_bundle(
            self.manifest, self.qwen, self.gemma, self.atomic, self.questions,
            expected_rows=2, expected_question_records=1, expected_question_failures=0,
            expected_question_sha256=question_sha,
        )
        self.assertTrue(report["valid"], report["errors"])

    def test_detects_manifest_identity_mismatch(self):
        artifact = json.loads(self.qwen.read_text())
        artifact["results"][0]["img_path"] = "wrong.png"
        self.qwen.write_text(json.dumps(artifact))
        report = self._validate()
        self.assertFalse(report["valid"])
        self.assertTrue(any("img_path" in error for error in report["errors"]))

    def test_rejects_nonfinite_and_out_of_range_probabilities(self):
        artifact = json.loads(self.gemma.read_text())
        artifact["results"][0]["normalized_yes_probability"] = float("nan")
        artifact["results"][1]["yes_no_total_probability_mass"] = 1.1
        self.gemma.write_text(json.dumps(artifact))
        report = self._validate()
        self.assertFalse(report["valid"])
        self.assertGreaterEqual(sum("finite probability" in e for e in report["errors"]), 2)

    def test_failure_row_must_have_null_scores_and_no_questions(self):
        artifact = json.loads(self.atomic.read_text())
        artifact["results"][1]["atomic_mean_raw"] = .5
        artifact["results"][1]["atomic_failure_count"] = 0
        self.atomic.write_text(json.dumps(artifact))
        report = self._validate()
        self.assertFalse(report["valid"])
        self.assertTrue(any("question-generation failure" in e for e in report["errors"]))

    def test_detects_question_sha_and_revision_mismatch(self):
        report = validate_bundle(
            self.manifest, self.qwen, self.gemma, self.atomic, self.questions,
            expected_rows=2, expected_question_revision="wrong", expected_question_sha256="0" * 64,
            expected_question_records=1, expected_question_failures=1,
        )
        self.assertFalse(report["valid"])
        self.assertTrue(any("revision" in e for e in report["errors"]))
        self.assertTrue(any("SHA-256" in e for e in report["errors"]))

    def test_detects_repeat_and_batch_structure_corruption(self):
        artifact = json.loads(self.qwen.read_text())
        artifact["determinism_repeat"]["absolute_difference"] = .2
        artifact["batch_consistency"]["batch_size"] = 99
        self.qwen.write_text(json.dumps(artifact))
        report = self._validate()
        self.assertFalse(report["valid"])
        self.assertTrue(any("repeat absolute_difference" in e for e in report["errors"]))
        self.assertTrue(any("batch_size" in e for e in report["errors"]))


if __name__ == "__main__":
    unittest.main()
