"""Compare two CSV/JSON inputs semantically and inspect byte formatting."""
import argparse
import csv
import hashlib
import io
import json
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("first", type=Path)
    parser.add_argument("second", type=Path)
    args = parser.parse_args()
    contents = [path.read_bytes() for path in (args.first, args.second)]
    def decode(data):
        text = data.decode("utf-8-sig")
        if args.first.suffix == ".json":
            return json.loads(text)
        return list(csv.DictReader(io.StringIO(text, newline="")))
    equal = decode(contents[0]) == decode(contents[1])
    print(json.dumps({"semantic_equal": equal, "files": [
        {"path": str(path), "sha256": hashlib.sha256(data).hexdigest(),
         "bytes": len(data), "crlf": data.count(b"\r\n"), "lf": data.count(b"\n"),
         "bom": data.startswith(b"\xef\xbb\xbf")}
        for path, data in zip((args.first, args.second), contents)]}))
    if not equal:
        raise SystemExit(2)


if __name__ == "__main__":
    main()
