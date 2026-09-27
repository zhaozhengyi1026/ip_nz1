import unittest

from scripts.merge_atomic_claim_retries import merge_artifacts


class MergeAtomicClaimRetriesTests(unittest.TestCase):
    def setUp(self):
        self.base = {
            "schema_version": 9,
            "pipeline": "p",
            "model_id": "m",
            "revision": "r",
            "records": [{"prompt_group": "g1", "prompt": "one"}],
            "failures": [
                {"prompt_group": "g2", "prompt": "two", "error": "first"},
                {"prompt_group": "g3", "prompt": "three", "error": "first"},
            ],
        }

    def test_success_replaces_failure_and_preserves_order(self):
        retry = {
            "schema_version": 9,
            "pipeline": "p",
            "model_id": "m",
            "revision": "r",
            "records": [{"prompt_group": "g2", "prompt": "two"}],
            "failures": [{"prompt_group": "g3", "prompt": "three", "error": "second"}],
        }
        merged = merge_artifacts(self.base, [("retry.json", "abc", retry)])
        self.assertEqual([item["prompt_group"] for item in merged["records"]], ["g1", "g2"])
        self.assertEqual([item["prompt_group"] for item in merged["failures"]], ["g3"])
        self.assertEqual(merged["failures"][0]["error"], "second")
        self.assertEqual(merged["retry_lineage"][0]["attempted_groups"], 2)

    def test_rejects_retry_of_existing_success(self):
        retry = {
            "schema_version": 9,
            "pipeline": "p",
            "model_id": "m",
            "revision": "r",
            "records": [{"prompt_group": "g1", "prompt": "one"}],
            "failures": [],
        }
        with self.assertRaisesRegex(ValueError, "not current failures"):
            merge_artifacts(self.base, [("retry.json", "abc", retry)])


if __name__ == "__main__":
    unittest.main()
