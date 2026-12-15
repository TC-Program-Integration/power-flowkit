"""Fails when a file under src/ is longer than the 175-line limit set in CONTRIBUTING.md."""

from __future__ import annotations

import sys
from pathlib import Path

LIMIT = 175


def main() -> int:
    """Prints each over-long source file and returns 1 if there is any, else 0."""
    root = Path(__file__).resolve().parent.parent / "src"
    too_long = [
        (path, count)
        for path in sorted(root.rglob("*.py"))
        if (count := len(path.read_text(encoding="utf-8").splitlines())) > LIMIT
    ]
    for path, count in too_long:
        print(f"{path.relative_to(root.parent)}: {count} lines (limit {LIMIT})")
    return 1 if too_long else 0


if __name__ == "__main__":
    sys.exit(main())
