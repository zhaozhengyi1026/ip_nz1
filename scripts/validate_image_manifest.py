#!/usr/bin/env python3
"""Validate that every manifest image exists, decodes, and matches a download report."""

from __future__ import annotations

import argparse
import binascii
import csv
import hashlib
import json
from pathlib import Path, PurePosixPath
from typing import Any

from PIL import Image


def safe_path(root: Path, relative: str) -> Path:
    path = PurePosixPath(relative.replace("\\", "/"))
    if path.is_absolute() or ".." in path.parts:
        raise ValueError(f"unsafe image path: {relative}")
    return root.joinpath(*path.parts)


def validate_images(
    manifest_path: Path, image_root: Path, download_report: dict[str, Any] | None = None
) -> dict[str, Any]:
    with manifest_path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or "sample_id" not in rows[0] or "img_path" not in rows[0]:
        raise ValueError("manifest must contain sample_id and img_path")
    sample_ids = [row["sample_id"] for row in rows]
    image_paths = [row["img_path"].replace("\\", "/") for row in rows]
    if len(sample_ids) != len(set(sample_ids)) or len(image_paths) != len(set(image_paths)):
        raise ValueError("manifest sample_id and img_path values must be unique")

    expected: dict[str, dict[str, Any]] | None = None
    if download_report is not None:
        report_files = download_report.get("files")
        if not isinstance(report_files, list):
            raise ValueError("download report files must be a list")
        expected = {item["img_path"]: item for item in report_files}
        if len(expected) != len(report_files) or set(expected) != set(image_paths):
            raise ValueError("download report paths do not exactly match manifest")

    total_bytes = 0
    formats: dict[str, int] = {}
    for row, relative in zip(rows, image_paths):
        path = safe_path(image_root, relative)
        payload = path.read_bytes()
        total_bytes += len(payload)
        if expected is not None:
            item = expected[relative]
            if len(payload) != item["bytes"]:
                raise ValueError(f"size mismatch: {relative}")
            if f"{binascii.crc32(payload) & 0xFFFFFFFF:08x}" != item["crc32"]:
                raise ValueError(f"CRC32 mismatch: {relative}")
            if hashlib.sha256(payload).hexdigest() != item["sha256"]:
                raise ValueError(f"SHA256 mismatch: {relative}")
            if row["sample_id"] != item["sample_id"]:
                raise ValueError(f"sample_id mismatch: {relative}")
        with Image.open(path) as image:
            image.verify()
            image_format = image.format or "unknown"
        formats[image_format] = formats.get(image_format, 0) + 1

    return {
        "valid": True,
        "manifest_rows": len(rows),
        "unique_sample_ids": len(set(sample_ids)),
        "unique_image_paths": len(set(image_paths)),
        "total_bytes": total_bytes,
        "formats": dict(sorted(formats.items())),
        "download_report_checked": download_report is not None,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--image-root", type=Path, required=True)
    parser.add_argument("--download-report", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    download_report = (
        json.loads(args.download_report.read_text(encoding="utf-8"))
        if args.download_report
        else None
    )
    report = validate_images(args.manifest, args.image_root, download_report)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(f"validated {report['manifest_rows']} images, {report['total_bytes']} bytes")


if __name__ == "__main__":
    main()
