import binascii
import csv
import hashlib
import tempfile
import unittest
from pathlib import Path

from PIL import Image

from scripts.validate_image_manifest import validate_images


class ValidateImageManifestTests(unittest.TestCase):
    def test_validates_manifest_report_hashes_and_decode(self):
        Path("Temp").mkdir(exist_ok=True)
        with tempfile.TemporaryDirectory(dir="Temp") as directory:
            root = Path(directory)
            image_root = root / "images"
            image_path = image_root / "model" / "one.png"
            image_path.parent.mkdir(parents=True)
            Image.new("RGB", (2, 3), "red").save(image_path)
            payload = image_path.read_bytes()
            manifest = root / "manifest.csv"
            with manifest.open("w", newline="", encoding="utf-8") as handle:
                writer = csv.DictWriter(handle, fieldnames=["sample_id", "img_path"])
                writer.writeheader()
                writer.writerow({"sample_id": "s1", "img_path": "model/one.png"})
            download_report = {
                "files": [
                    {
                        "sample_id": "s1",
                        "img_path": "model/one.png",
                        "bytes": len(payload),
                        "crc32": f"{binascii.crc32(payload) & 0xFFFFFFFF:08x}",
                        "sha256": hashlib.sha256(payload).hexdigest(),
                    }
                ]
            }
            report = validate_images(manifest, image_root, download_report)
            self.assertTrue(report["valid"])
            self.assertEqual(report["formats"], {"PNG": 1})


if __name__ == "__main__":
    unittest.main()
