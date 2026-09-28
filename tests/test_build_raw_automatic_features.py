import csv
import hashlib
import json
import shutil
import unittest
from pathlib import Path

from scripts.build_raw_automatic_features import write_frozen_bundle


class RawAutomaticFeatureTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_build_raw_automatic_features"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.manifest = self.temp / "manifest.csv"
        self.manifest.write_text(
            "sample_id,prompt_group,generator,img_path,prompt\n"
            "s2,p2,g,g/p2.png,prompt two\n"
            "s1,p1,g,g/p1.png,prompt one\n", encoding="utf-8"
        )
        self.manifest_sha = hashlib.sha256(self.manifest.read_bytes()).hexdigest()
        self.questions = self.temp / "questions.json"
        self.questions.write_text('{"schema_version":9}', encoding="utf-8")
        self.questions_sha = hashlib.sha256(self.questions.read_bytes()).hexdigest()

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def _write(self, name, value):
        path = self.temp / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def _holistic(self, model, revision, scores=(0.8, 0.2)):
        return {
            "model_id": model, "revision": revision,
            "manifest_sha256": self.manifest_sha, "failures": [],
            "results": [
                {"sample_id": "s2", "prompt_group": "p2", "generator": "g",
                 "img_path": "g/p2.png", "normalized_yes_probability": scores[0]},
                {"sample_id": "s1", "prompt_group": "p1", "generator": "g",
                 "img_path": "g/p1.png", "normalized_yes_probability": scores[1]},
            ],
        }

    def _atomic(self):
        return {
            "model_id": "atomic", "revision": "ar", "manifest_sha256": self.manifest_sha,
            "question_artifact_sha256": self.questions_sha, "failures": [],
            "results": [
                {"sample_id": "s2", "prompt_group": "p2", "generator": "g",
                 "img_path": "g/p2.png", "atomic_mean_raw": 0.5, "atomic_min_raw": 0.3,
                 "atomic_question_count": 2, "atomic_invalid_count": 0,
                 "atomic_failure_count": 0, "coverage_pass": True},
                {"sample_id": "s1", "prompt_group": "p1", "generator": "g",
                 "img_path": "g/p1.png", "atomic_mean_raw": None, "atomic_min_raw": None,
                 "atomic_question_count": 0, "atomic_invalid_count": 0,
                 "atomic_failure_count": 1, "coverage_pass": False},
            ],
        }

    def _validation_for(self, j1, j2, atomic):
        return self._write("validation.json", {
            "schema_version": 1, "validation_type": "label_free_inference_bundle",
            "valid": True, "human_labels_read": False, "error_count": 0, "errors": [],
            "input_sha256": {
                "manifest": self.manifest_sha,
                "questions": self.questions_sha,
                "qwen_holistic": hashlib.sha256(j1.read_bytes()).hexdigest(),
                "gemma_holistic": hashlib.sha256(j2.read_bytes()).hexdigest(),
                "atomic": hashlib.sha256(atomic.read_bytes()).hexdigest(),
            },
        })

    def _run(self):
        j1 = self._write("j1.json", self._holistic("j1", "r1"))
        j2 = self._write("j2.json", self._holistic("j2", "r2", (0.4, 0.6)))
        atomic = self._write("atomic.json", self._atomic())
        validation = self._validation_for(j1, j2, atomic)
        output, receipt = self.temp / "features.csv", self.temp / "receipt.json"
        result = write_frozen_bundle(
            manifest_path=self.manifest, judge_1_path=j1, judge_2_path=j2,
            atomic_path=atomic, questions_path=self.questions,
            validation_report_path=validation, output_path=output,
            receipt_path=receipt, expected_rows=2,
        )
        return output, receipt, result

    def test_builds_in_manifest_order_and_freezes_lineage(self):
        output, receipt_path, receipt = self._run()
        with output.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["sample_id"] for row in rows], ["s2", "s1"])
        self.assertAlmostEqual(float(rows[0]["holistic_mean_raw_uncalibrated"]), 0.6)
        self.assertAlmostEqual(float(rows[0]["disagreement_raw_uncalibrated"]), 0.4)
        self.assertEqual(rows[1]["atomic_failure"], "true")
        self.assertEqual(rows[1]["atomic_mean_raw"], "")
        self.assertEqual(receipt["atomic_failure_rows"], 1)
        self.assertFalse(receipt["human_labels_read"])
        self.assertEqual(receipt["question_artifact_sha256"], self.questions_sha)
        self.assertEqual(receipt["output_sha256"]["raw_features_csv"],
                         hashlib.sha256(output.read_bytes()).hexdigest())
        self.assertEqual(json.loads(receipt_path.read_text())["rows"], 2)

    def test_requires_matching_successful_bundle_validation_report(self):
        output, _, _ = self._run()
        output.unlink()
        report = self.temp / "validation.json"
        value = json.loads(report.read_text())
        value["input_sha256"]["atomic"] = "0" * 64
        report.write_text(json.dumps(value), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "does not match supplied inputs: atomic"):
            write_frozen_bundle(
                manifest_path=self.manifest, judge_1_path=self.temp / "j1.json",
                judge_2_path=self.temp / "j2.json", atomic_path=self.temp / "atomic.json",
                questions_path=self.questions, validation_report_path=report,
                output_path=output, receipt_path=self.temp / "receipt2.json", expected_rows=2,
            )
        self.assertFalse(output.exists())

    def test_rejects_manifest_label_column(self):
        self.manifest.write_text(
            "sample_id,prompt_group,generator,img_path,label\ns1,p1,g,g/p.png,1\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "forbidden label fields"):
            self._run()

    def test_rejects_wrong_lineage(self):
        atomic = self._atomic()
        atomic["manifest_sha256"] = "0" * 64
        j1 = self._write("j1.json", self._holistic("j1", "r1"))
        j2 = self._write("j2.json", self._holistic("j2", "r2"))
        ap = self._write("atomic.json", atomic)
        with self.assertRaisesRegex(ValueError, "manifest_sha256"):
            write_frozen_bundle(
                manifest_path=self.manifest, judge_1_path=j1, judge_2_path=j2,
                atomic_path=ap, questions_path=self.questions,
                validation_report_path=self._validation_for(j1, j2, ap), output_path=self.temp / "out.csv",
                receipt_path=self.temp / "receipt.json", expected_rows=2,
            )

    def test_rejects_holistic_failure(self):
        j1_value = self._holistic("j1", "r1")
        j1_value["failures"] = [{"sample_id": "s1"}]
        j1 = self._write("j1.json", j1_value)
        j2 = self._write("j2.json", self._holistic("j2", "r2"))
        atomic = self._write("atomic.json", self._atomic())
        with self.assertRaisesRegex(ValueError, "inference failures"):
            write_frozen_bundle(
                manifest_path=self.manifest, judge_1_path=j1, judge_2_path=j2,
                atomic_path=atomic, questions_path=self.questions,
                validation_report_path=self._validation_for(j1, j2, atomic), output_path=self.temp / "out.csv",
                receipt_path=self.temp / "receipt.json", expected_rows=2,
            )


if __name__ == "__main__":
    unittest.main()
