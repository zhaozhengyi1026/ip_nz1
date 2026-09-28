import hashlib
import json
from pathlib import Path


def write_application_receipt(path: Path, feature_path: Path, rows: int) -> None:
    path.write_text(
        json.dumps({
            "schema_version": 1,
            "application_type": "frozen_development_calibration_to_label_free_test",
            "human_labels_read": False,
            "rows": rows,
            "output_sha256": hashlib.sha256(feature_path.read_bytes()).hexdigest(),
        }),
        encoding="utf-8",
    )
