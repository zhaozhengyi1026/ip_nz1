#!/usr/bin/env python3
"""Fetch selected EvalMuse images from its split ZIP using HTTP byte ranges.

The official dataset stores a single ZIP as six ``images.zip.part-*`` files
(about 54.5 GB total).  This utility reads the ZIP64 central directory first,
then downloads only the compressed byte ranges needed by a CSV manifest.
"""

from __future__ import annotations

import argparse
import binascii
import csv
import hashlib
import http.client
import json
import os
import struct
import time
import urllib.error
import urllib.request
import zlib
from pathlib import Path, PurePosixPath
from typing import Any


REPO_ID = "DY-Evalab/EvalMuse"
DEFAULT_REVISION = "fd2087b4bde6486ee1358a4ee546e3ee6c1860a6"
API_ROOT = f"https://huggingface.co/api/datasets/{REPO_ID}"
RESOLVE_ROOT = f"https://huggingface.co/datasets/{REPO_ID}/resolve"
EOCD = b"PK\x05\x06"
ZIP64_EOCD = b"PK\x06\x06"
CENTRAL_HEADER = b"PK\x01\x02"
LOCAL_HEADER = b"PK\x03\x04"


def request_bytes(url: str, byte_range: tuple[int, int] | None = None, retries: int = 5) -> bytes:
    headers = {"User-Agent": "ip-nz1-evalmuse-range-fetch/1.0"}
    if byte_range is not None:
        headers["Range"] = f"bytes={byte_range[0]}-{byte_range[1]}"
    last_error: Exception | None = None
    for attempt in range(retries):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120) as response:
                payload = response.read()
                if byte_range is not None:
                    expected = byte_range[1] - byte_range[0] + 1
                    if response.status != 206 or len(payload) != expected:
                        raise RuntimeError(
                            f"invalid range response: status={response.status}, "
                            f"expected={expected}, received={len(payload)}, url={url}"
                        )
                return payload
        except (OSError, RuntimeError, urllib.error.URLError, http.client.IncompleteRead) as error:
            last_error = error
            if attempt + 1 < retries:
                time.sleep(2**attempt)
    raise RuntimeError(f"request failed after {retries} attempts: {url}") from last_error


def repository_parts(revision: str) -> list[dict[str, Any]]:
    url = f"{API_ROOT}/tree/{revision}?recursive=true&expand=false"
    listing = json.loads(request_bytes(url))
    parts = [
        {"path": item["path"], "size": int(item["size"])}
        for item in listing
        if item.get("type") == "file" and item["path"].startswith("images.zip.part-")
    ]
    parts.sort(key=lambda item: item["path"])
    if not parts:
        raise RuntimeError(f"no images.zip.part-* files found at revision {revision}")
    for index, part in enumerate(parts):
        part["start"] = sum(item["size"] for item in parts[:index])
        part["end"] = part["start"] + part["size"]
    return parts


class MultipartReader:
    def __init__(self, revision: str, parts: list[dict[str, Any]]) -> None:
        self.revision = revision
        self.parts = parts
        self.total_size = parts[-1]["end"]
        self.bytes_downloaded = 0

    def read(self, start: int, length: int) -> bytes:
        if start < 0 or length < 0 or start + length > self.total_size:
            raise ValueError(f"range outside multipart file: start={start}, length={length}")
        chunks: list[bytes] = []
        cursor = start
        stop = start + length
        for part in self.parts:
            if cursor >= stop:
                break
            if part["end"] <= cursor or part["start"] >= stop:
                continue
            local_start = max(cursor, part["start"]) - part["start"]
            local_stop = min(stop, part["end"]) - part["start"] - 1
            url = f"{RESOLVE_ROOT}/{self.revision}/{part['path']}"
            chunk = request_bytes(url, (local_start, local_stop))
            chunks.append(chunk)
            self.bytes_downloaded += len(chunk)
            cursor += len(chunk)
        payload = b"".join(chunks)
        if len(payload) != length:
            raise RuntimeError(f"multipart short read: expected={length}, received={len(payload)}")
        return payload


def zip64_directory(reader: MultipartReader) -> tuple[int, int, int]:
    tail_length = min(reader.total_size, 131_072)
    tail = reader.read(reader.total_size - tail_length, tail_length)
    eocd_position = tail.rfind(EOCD)
    zip64_position = tail.rfind(ZIP64_EOCD, 0, eocd_position)
    if eocd_position < 0 or zip64_position < 0:
        raise RuntimeError("ZIP64 end records not found in archive tail")
    record = struct.unpack_from("<4sQ2H2L4Q", tail, zip64_position)
    entry_count, directory_size, directory_offset = record[7], record[8], record[9]
    return int(entry_count), int(directory_size), int(directory_offset)


def zip64_values(extra: bytes) -> list[int]:
    cursor = 0
    while cursor + 4 <= len(extra):
        field_id, field_size = struct.unpack_from("<HH", extra, cursor)
        value = extra[cursor + 4 : cursor + 4 + field_size]
        if field_id == 0x0001:
            if len(value) % 8:
                raise RuntimeError("malformed ZIP64 extended information field")
            return list(struct.unpack(f"<{len(value) // 8}Q", value))
        cursor += 4 + field_size
    return []


def central_entries(payload: bytes, expected_count: int) -> dict[str, dict[str, int]]:
    entries: dict[str, dict[str, int]] = {}
    cursor = 0
    while cursor + 46 <= len(payload) and payload[cursor : cursor + 4] == CENTRAL_HEADER:
        header = struct.unpack_from("<4s6H3L5H2L", payload, cursor)
        method, crc32, compressed, uncompressed = header[4], header[7], header[8], header[9]
        name_length, extra_length, comment_length = header[10], header[11], header[12]
        local_offset = header[16]
        name_start = cursor + 46
        name = payload[name_start : name_start + name_length].decode("utf-8")
        extra = payload[name_start + name_length : name_start + name_length + extra_length]
        zip64 = iter(zip64_values(extra))
        if uncompressed == 0xFFFFFFFF:
            uncompressed = next(zip64)
        if compressed == 0xFFFFFFFF:
            compressed = next(zip64)
        if local_offset == 0xFFFFFFFF:
            local_offset = next(zip64)
        entries[name] = {
            "method": int(method),
            "crc32": int(crc32),
            "compressed_size": int(compressed),
            "uncompressed_size": int(uncompressed),
            "local_offset": int(local_offset),
        }
        cursor += 46 + name_length + extra_length + comment_length
    if len(entries) != expected_count or cursor != len(payload):
        raise RuntimeError(
            f"central directory mismatch: parsed={len(entries)}/{expected_count}, "
            f"bytes={cursor}/{len(payload)}"
        )
    return entries


def manifest_targets(path: Path) -> list[dict[str, str]]:
    with path.open(newline="", encoding="utf-8-sig") as handle:
        rows = list(csv.DictReader(handle))
    if not rows or "img_path" not in rows[0]:
        raise ValueError("manifest must contain at least one row and an img_path column")
    return rows


def safe_output(root: Path, relative: str) -> Path:
    posix = PurePosixPath(relative)
    if posix.is_absolute() or ".." in posix.parts:
        raise ValueError(f"unsafe manifest path: {relative}")
    return root.joinpath(*posix.parts)


def extract_member(reader: MultipartReader, entry: dict[str, int]) -> bytes:
    offset = entry["local_offset"]
    header = reader.read(offset, 30)
    if header[:4] != LOCAL_HEADER:
        raise RuntimeError(f"local ZIP header not found at offset {offset}")
    fields = struct.unpack("<4s5H3L2H", header)
    name_length, extra_length = fields[9], fields[10]
    compressed = reader.read(offset + 30 + name_length + extra_length, entry["compressed_size"])
    if entry["method"] == 0:
        payload = compressed
    elif entry["method"] == 8:
        payload = zlib.decompress(compressed, -zlib.MAX_WBITS)
    else:
        raise RuntimeError(f"unsupported ZIP compression method: {entry['method']}")
    crc32 = binascii.crc32(payload) & 0xFFFFFFFF
    if len(payload) != entry["uncompressed_size"] or crc32 != entry["crc32"]:
        raise RuntimeError(
            f"member verification failed: size={len(payload)}/{entry['uncompressed_size']}, "
            f"crc32={crc32:08x}/{entry['crc32']:08x}"
        )
    return payload


def verified_existing(path: Path, entry: dict[str, int]) -> bytes | None:
    """Return an existing member only when size and ZIP CRC both match."""
    if not path.is_file() or path.stat().st_size != entry["uncompressed_size"]:
        return None
    payload = path.read_bytes()
    return payload if (binascii.crc32(payload) & 0xFFFFFFFF) == entry["crc32"] else None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--revision", default=DEFAULT_REVISION)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    rows = manifest_targets(args.manifest)
    parts = repository_parts(args.revision)
    reader = MultipartReader(args.revision, parts)
    expected_count, directory_size, directory_offset = zip64_directory(reader)
    entries = central_entries(reader.read(directory_offset, directory_size), expected_count)

    results: list[dict[str, Any]] = []
    reused_files = 0
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for row in rows:
        relative = row["img_path"].replace("\\", "/")
        archive_name = f"dataset/images/{relative}"
        if archive_name not in entries:
            raise KeyError(f"manifest target not present in archive: {archive_name}")
        destination = safe_output(args.output_dir, relative)
        destination.parent.mkdir(parents=True, exist_ok=True)
        entry = entries[archive_name]
        payload = verified_existing(destination, entry)
        source = "downloaded"
        if payload is not None:
            source = "reused_verified"
            reused_files += 1
        if payload is None:
            payload = extract_member(reader, entry)
            destination.write_bytes(payload)
        result = {
            "sample_id": row.get("sample_id", ""),
            "img_path": relative,
            "archive_name": archive_name,
            "bytes": len(payload),
            "crc32": f"{binascii.crc32(payload) & 0xFFFFFFFF:08x}",
            "sha256": hashlib.sha256(payload).hexdigest(),
            "source": source,
        }
        results.append(result)
        print(
            f"{source} {relative}: {len(payload)} bytes, sha256={result['sha256']}",
            flush=True,
        )

    report = {
        "dataset_repo": REPO_ID,
        "revision": args.revision,
        "archive_total_bytes": reader.total_size,
        "archive_entry_count": expected_count,
        "http_bytes_downloaded": reader.bytes_downloaded,
        "reused_verified_files": reused_files,
        "downloaded_files": len(results) - reused_files,
        "manifest": os.fspath(args.manifest),
        "output_dir": os.fspath(args.output_dir),
        "files": results,
    }
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"wrote report: {args.report}", flush=True)


if __name__ == "__main__":
    main()
