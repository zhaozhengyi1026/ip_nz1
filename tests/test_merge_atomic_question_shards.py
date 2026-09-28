import json
import shutil
import unittest
from pathlib import Path

from scripts.merge_atomic_question_shards import STATIC_FIELDS, merge_shards


class MergeQuestionShardsTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(__file__).resolve().parents[1]
        self.temp = self.root / "Temp" / "test_merge_atomic_question_shards"
        shutil.rmtree(self.temp, ignore_errors=True)
        self.temp.mkdir(parents=True)
        self.manifest = self.temp / "manifest.csv"
        self.manifest.write_text(
            "sample_id,prompt_group,prompt\ns2,p2,two\ns1,p1,one\ns3,p2,two\n",
            encoding="utf-8",
        )
        base = {
            "schema_version": 9, "pipeline": "p", "model_id": "m", "revision": "r",
            "dtype": "b", "device": "gpu", "python_version": "3",
            "torch_version": "t", "transformers_version": "x",
            "claim_system_prompt": "c", "claim_repair_system_prompt": "cr",
            "question_system_prompt": "q", "load_seconds": 1,
            "inference_peak_memory_bytes": 10, "determinism_repeat": None,
        }
        self.shard1 = self.temp / "s1.json"
        self.shard2 = self.temp / "s2.json"
        self.shard1.write_text(json.dumps({**base, "records": [{"prompt_group": "p1", "prompt": "one"}], "failures": []}))
        self.shard2.write_text(json.dumps({**base, "records": [], "failures": [{"prompt_group": "p2", "prompt": "two"}]}))

    def tearDown(self):
        shutil.rmtree(self.temp, ignore_errors=True)

    def test_merges_in_manifest_prompt_order(self):
        merged = merge_shards(self.manifest, [self.shard1, self.shard2])
        self.assertEqual([row["prompt_group"] for row in merged["records"]], ["p1"])
        self.assertEqual([row["prompt_group"] for row in merged["failures"]], ["p2"])
        self.assertEqual(len(merged["shard_lineage"]), 2)
        self.assertEqual(merged["load_seconds"], 2)

    def test_rejects_duplicate_group(self):
        value = json.loads(self.shard2.read_text())
        value["failures"][0]["prompt_group"] = "p1"
        value["failures"][0]["prompt"] = "one"
        self.shard2.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError, "duplicate prompt_group"):
            merge_shards(self.manifest, [self.shard1, self.shard2])


if __name__ == "__main__":
    unittest.main()
