"""Check numeric citation and reference coverage in the manuscript."""

from pathlib import Path
import re


MANUSCRIPT = Path(__file__).resolve().parents[1] / "research" / "manuscript_v0.md"


def main() -> None:
    text = MANUSCRIPT.read_text(encoding="utf-8")
    body, separator, references = text.partition("\n## References\n")
    if not separator:
        raise SystemExit("missing '## References' section")

    cited: set[int] = set()
    for group in re.findall(r"\[([0-9,–-]+)\]", body):
        for part in group.split(","):
            bounds = re.split(r"[–-]", part)
            if len(bounds) == 1:
                cited.add(int(bounds[0]))
            elif len(bounds) == 2:
                cited.update(range(int(bounds[0]), int(bounds[1]) + 1))
            else:
                errors = [f"invalid citation range: [{group}]"]
                raise SystemExit("; ".join(errors))
    # Mathematical score domains such as [0,1] are not citations.
    cited.discard(0)
    listed = [int(value) for value in re.findall(r"(?m)^(\d+)\. ", references)]
    expected = list(range(1, len(listed) + 1))

    errors: list[str] = []
    if listed != expected:
        errors.append(f"reference numbering is not contiguous: {listed}")
    missing = set(listed) - cited
    unknown = cited - set(listed)
    if missing:
        errors.append(f"uncited references: {sorted(missing)}")
    if unknown:
        errors.append(f"citations without references: {sorted(unknown)}")
    if errors:
        raise SystemExit("; ".join(errors))

    print(f"OK: {len(listed)} references; every reference is cited; no unknown citations")


if __name__ == "__main__":
    main()
