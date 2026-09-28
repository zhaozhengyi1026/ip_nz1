import csv
import shutil
import unittest
from pathlib import Path

from scripts.prepare_test_manifest import prepare


class PrepareTestManifestTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_prepare_test_manifest"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.source = self.temp / "source.csv"
        self.source.write_text(
            "sample_id,prompt_group,prompt,generator,img_path,experiment_pool\n"
            "d,pd,dev,g,g/d.png,development\n"
            "s1,p1,one,g,g/1.png,test_seen_generators\n"
            "s2,p1,one,h,h/1.png,test_heldout_generator\n"
            "s3,p2,two,g,g/2.png,test_seen_generators\n",
            encoding="utf-8",
        )

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_filters_development_and_preserves_paired_prompts(self):
        output, summary = self.temp / "test.csv", self.temp / "summary.json"
        result = prepare(self.source, output, summary, expected_rows=3, expected_prompts=2)
        with output.open(newline="", encoding="utf-8") as handle:
            rows = list(csv.DictReader(handle))
        self.assertEqual([row["sample_id"] for row in rows], ["s1", "s2", "s3"])
        self.assertEqual(result["pool_counts"]["test_heldout_generator"], 1)
        self.assertFalse(result["human_labels_read"])

    def test_rejects_label_bearing_source(self):
        self.source.write_text(
            "sample_id,prompt_group,prompt,generator,img_path,experiment_pool,label\n"
            "s,p,p,g,g/p.png,test_seen_generators,1\n",
            encoding="utf-8",
        )
        with self.assertRaisesRegex(ValueError, "forbidden label fields"):
            prepare(self.source, self.temp / "out.csv", self.temp / "summary.json", 1, 1)


if __name__ == "__main__":
    unittest.main()
