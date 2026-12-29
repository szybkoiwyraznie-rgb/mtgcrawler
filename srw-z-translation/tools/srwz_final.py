#!/usr/bin/env python3
"""Final SRW Z installer entry point: selected D, 4K width, no review candidates.

The wrapper deliberately fixes the visual algorithm to Real-ESRGAN Anime 6B
x4.  It does not enable a contact sheet or a narrower, name-based subset: the
batch ledger must retain every discovered picture and every unresolved case.
"""
from __future__ import annotations

import sys
from typing import Sequence

try:
    from . import srwz_batch as batch
except ImportError:  # direct execution from the Windows kit
    import srwz_batch as batch


def main(argv: Sequence[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    if "--help" in args or "-h" in args:
        return batch.main([
            "--upscale", "d", "--factor", "4", "--d-target-width", "3840",
            "--no-contact-sheet", *args,
        ])
    forbidden = {"--upscale", "--factor", "--target-4k", "--target-width", "--target-height"}
    if any(arg in forbidden or any(arg.startswith(option + "=") for option in forbidden)
           for arg in args):
        print("error: the final installer always uses selected D x4 with an "
              "aspect-preserving target width; historical scaler/canvas options are disabled",
              file=sys.stderr)
        return 2
    if not any(arg == "--d-target-width" or arg.startswith("--d-target-width=")
               for arg in args):
        args.extend(["--d-target-width", "3840"])
    if "--no-contact-sheet" not in args:
        args.append("--no-contact-sheet")
    return batch.main(["--upscale", "d", "--factor", "4", *args])


if __name__ == "__main__":
    raise SystemExit(main())
