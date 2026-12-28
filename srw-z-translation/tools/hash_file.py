#!/usr/bin/env python3
"""Stream a file's SHA-256 into a small receipt file (used by the BAT kit)."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if len(args) != 2:
        print("usage: hash_file.py INPUT OUTPUT", file=sys.stderr)
        return 2
    source = Path(args[0])
    target = Path(args[1])
    digest = hashlib.sha256()
    with source.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(f"{digest.hexdigest()}  {source.name}\n", encoding="ascii")
    print(f"SHA-256 {source}: {digest.hexdigest()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
