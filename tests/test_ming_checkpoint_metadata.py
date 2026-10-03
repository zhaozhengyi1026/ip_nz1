import unittest
from scripts.probe_ming_checkpoint_metadata import validate_configs


class MingMetadataTests(unittest.TestCase):
    def setUp(self):
        self.transformer = dict(alignment_padding_mode='zero_masked',multi_frame_output=False)
        self.vae = dict(_class_name='AutoencoderKLQwenImage',input_channels=4)

    def test_generation_capability(self):
        self.assertEqual(validate_configs(self.transformer,self.vae)['task'],'text-to-image')

    def test_rejects_layer_or_missing_capability(self):
        for transformer in ({},dict(alignment_padding_mode='learned',multi_frame_output=True)):
            with self.assertRaises(ValueError): validate_configs(transformer,self.vae)

    def test_rejects_invalid_or_conflicting_vae_channels(self):
        for value in (True,3,'4'):
            with self.assertRaises(ValueError): validate_configs(self.transformer,dict(self.vae,input_channels=value))
        with self.assertRaises(ValueError): validate_configs(self.transformer,dict(self.vae,in_channels=3))


if __name__ == '__main__': unittest.main()
