import shutil
import unittest
from pathlib import Path

from scripts.build_failure_review_ui import build


class BuildFailureReviewUiTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_build_failure_review_ui"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_builds_complete_local_blind_review(self):
        review = self.root / "research/artifacts/evalmuse_test_2600_failure_review_hidden_labels.csv"
        images = self.root / "data/evalmuse_test_2600/images"
        if not review.is_file() or not images.is_dir():
            self.skipTest("private review manifest or local EvalMuse images are unavailable")
        output = self.temp / "review_hidden_labels.html"
        receipt = build(
            review, images, output,
        )
        document = output.read_text(encoding="utf-8")
        self.assertEqual(receipt["case_count"], 64)
        self.assertEqual(document.count("file:///"), 64)
        self.assertNotIn("__CASES__", document)
        self.assertIn("BLIND REVIEW SEAL", document)
        self.assertIn("Seal visual judgment & reveal evidence", document)
        self.assertIn("failure_review_annotations_hidden_labels.csv", document)

    def test_rejects_nonignored_style_name(self):
        with self.assertRaisesRegex(ValueError, "must contain hidden_labels"):
            build(Path("missing.csv"), Path("missing"), self.temp / "unsafe.html")


if __name__ == "__main__":
    unittest.main()
