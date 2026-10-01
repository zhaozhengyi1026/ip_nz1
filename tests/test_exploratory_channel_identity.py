import unittest
from scripts.exploratory_channel_identity import identity, verify_binding


class ChannelIdentityTests(unittest.TestCase):
    def artifact(self):
        return {'model_id': 'qwen', 'revision': 'fixed', 'question_template': 'original',
                'results': [{'normalized_yes_probability': .7}]}

    def test_correct_channel_passes(self):
        artifact = self.artifact()
        verify_binding({'channel_identity': identity(artifact)}, artifact)

    def test_each_channel_component_is_bound(self):
        artifact = self.artifact()
        receipt = {'channel_identity': identity(artifact)}
        for field in ('model_id', 'revision', 'question_template'):
            changed = {**artifact, field: 'other'}
            with self.assertRaises(ValueError):
                verify_binding(receipt, changed)
        with self.assertRaises(ValueError):
            verify_binding(receipt, {**artifact, 'results': [{'questions': []}]})

    def test_empty_or_mixed_channel_rejected(self):
        for rows in ([], [{'questions': []}, {}]):
            with self.assertRaises(ValueError):
                identity({**self.artifact(), 'results': rows})
