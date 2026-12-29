#!/usr/bin/env python3
"""Local SRW Z TIM2 extraction and genuine xBRZ scaling pipeline.

Example (all paths are local; no upload is performed)::

    python tools/srwz_pipeline.py run \
      --image local/inputs/data/KvMData.bin --image-offset 0x10480 \
      --palette local/inputs/data/KvMData.bin --palette-offset 0x10480 \
      --palette-unit 1 --alpha-ta0 128 --alpha-ta1 128 --alpha-aem 0 \
      --factor 4 --output-dir local/out/control

The palette is an explicit candidate association.  The command does not infer
it from filename similarity, duplicate colors, or a coincidental pixel match.
Factor 1 writes only the decoded original.  Factors 2--6 call the vendored
xBRZ implementation.  Optional canvas dimensions add transparent padding;
they do not pretend that a non-integer xBRZ scale or a PCSX2 runtime test has
been performed.  ``--shade-boost-preview`` writes a separate post-scale visual
preview; the decoded original and xBRZ output remain raw because PCSX2 applies
Shade Boost after scene composition, not while loading replacement PNGs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Sequence

import numpy as np

try:
    from . import srwz_color as color
    from . import srwz_texture as texture
    from . import xbrz
except ImportError:  # direct script execution
    import srwz_color as color
    import srwz_texture as texture
    import xbrz


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _picture(source: Path, offset: int, index: int) -> tuple[bytes, dict]:
    data = source.read_bytes()
    pictures = texture.parse_tim2(data, offset)
    if not 0 <= index < len(pictures):
        raise texture.TIM2Error(f"picture index {index} outside {len(pictures)} pictures")
    return data, pictures[index]


def _canvas(image: np.ndarray, width: int | None, height: int | None) -> tuple[np.ndarray, dict]:
    """Add transparent right/bottom padding without resampling the image."""

    current_h, current_w = image.shape[:2]
    target_w = current_w if width is None else width
    target_h = current_h if height is None else height
    if target_w < current_w or target_h < current_h:
        raise ValueError(f"canvas {target_w}x{target_h} is smaller than scaled image {current_w}x{current_h}")
    if (target_w, target_h) == (current_w, current_h):
        return image, {"width": target_w, "height": target_h, "padding": "none"}
    result = np.zeros((target_h, target_w, 4), dtype=np.uint8)
    result[:current_h, :current_w] = image
    return result, {"width": target_w, "height": target_h,
                    "padding": "transparent right/bottom; no resampling"}


def run(args: argparse.Namespace) -> dict:
    image_source = Path(args.image)
    image_data, image_picture = _picture(image_source, args.image_offset, args.image_picture)
    if args.palette is None and args.palette_offset is not None:
        raise texture.TIM2Error("--palette-offset requires --palette")
    if args.palette is not None and args.palette_offset is None:
        raise texture.TIM2Error("--palette requires --palette-offset")
    if args.palette is None:
        palette_source = image_source
        palette_data, palette_picture = image_data, image_picture
    else:
        palette_source = Path(args.palette)
        palette_data, palette_picture = _picture(palette_source, args.palette_offset, args.palette_picture)
    direct_color = image_picture["psm"] in (texture.PSMCT32, texture.PSMCT24, texture.PSMCT16)
    if direct_color and (args.palette is not None or args.palette_offset is not None):
        raise texture.DecodeError("palette arguments are not used for direct-color PSMCT32/24/16")
    alpha = texture.AlphaMode(args.alpha_ta0, args.alpha_ta1, args.alpha_aem)
    permutation = None if args.palette_permutation == "default" else args.palette_permutation
    rgba = texture.decode_rgba(
        image_picture, image_data, palette_picture, palette_data,
        unit=args.palette_unit, alpha=alpha, entries=args.palette_entries,
        permutation=permutation,
    )
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)
    from PIL import Image
    original_path = output_dir / "original.png"
    Image.fromarray(rgba, "RGBA").save(original_path, format="PNG")
    manifest = {
        "status": "candidate extraction; not a runtime association or emulator validation",
        "image": {"source": str(image_source), "sha256": _sha256(image_source),
                  "tim2_offset": args.image_offset, "picture": image_picture["pic_index"],
                  "psm": image_picture["psm"], "dimensions": [image_picture["w"], image_picture["h"]]},
        "palette": {"source": str(palette_source), "sha256": _sha256(palette_source),
                    "tim2_offset": args.palette_offset if args.palette is not None else args.image_offset,
                    "picture": palette_picture["pic_index"], "unit": args.palette_unit,
                    "entries": args.palette_entries, "permutation": permutation or "default",
                    "used": not direct_color,
                    "note": "not used for direct-color PSMCT32/24/16" if direct_color else "explicit candidate association",
                    "alpha_assumption": [alpha.ta0, alpha.ta1, alpha.aem]},
        "original": {"file": original_path.name, "dimensions": [rgba.shape[1], rgba.shape[0]],
                     "sha256": _sha256(original_path)},
        "scale": {"algorithm": "none", "factor": 1},
    }
    scaled = rgba
    if args.factor != 1:
        scaled = xbrz.scale_rgba(rgba, args.factor, args.library)
        scaled_path = output_dir / f"xbrz_x{args.factor}.png"
        Image.fromarray(scaled, "RGBA").save(scaled_path, format="PNG")
        manifest["scale"] = {"algorithm": "xBRZ", "factor": args.factor,
                             "library": str(args.library) if args.library else str(xbrz.DEFAULT_LIBRARY),
                             "file": scaled_path.name, "dimensions": [scaled.shape[1], scaled.shape[0]],
                             "sha256": _sha256(scaled_path)}
    if args.canvas_width is not None or args.canvas_height is not None:
        scaled, canvas = _canvas(scaled, args.canvas_width, args.canvas_height)
        canvas_path = output_dir / "canvas.png"
        Image.fromarray(scaled, "RGBA").save(canvas_path, format="PNG")
        manifest["canvas"] = {**canvas, "file": canvas_path.name, "sha256": _sha256(canvas_path)}

    # Keep the decoded and xBRZ outputs untouched.  PCSX2 applies Shade Boost
    # after scene composition, so a baked-in preview would otherwise be boosted
    # a second time when the replacement is displayed.
    preview_profile = color.preview_from_args(args)
    if preview_profile is not None:
        preview = preview_profile.apply(scaled)
        preview_path = output_dir / "shadeboost_preview.png"
        Image.fromarray(preview, "RGBA").save(preview_path, format="PNG")
        manifest["color_preview"] = {
            **preview_profile.as_dict(),
            "file": preview_path.name,
            "dimensions": [preview.shape[1], preview.shape[0]],
            "sha256": _sha256(preview_path),
        }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return manifest


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    run_parser = sub.add_parser("run", help="extract one candidate and optionally scale it")
    run_parser.add_argument("--image", required=True)
    run_parser.add_argument("--image-offset", type=lambda x: int(x, 0), required=True)
    run_parser.add_argument("--image-picture", type=int, default=0)
    run_parser.add_argument("--palette")
    run_parser.add_argument("--palette-offset", type=lambda x: int(x, 0))
    run_parser.add_argument("--palette-picture", type=int, default=0)
    run_parser.add_argument("--palette-unit", type=int, default=0)
    run_parser.add_argument("--palette-entries", type=int, choices=(16, 32, 256))
    run_parser.add_argument("--palette-permutation", choices=("default", "none", "tested-256", "pcsx2-t32i4", "pcsx2-t16i4", "pcsx2-t16i8", "pcsx2-t32i8"), default="default")
    run_parser.add_argument("--alpha-ta0", type=int, default=128)
    run_parser.add_argument("--alpha-ta1", type=int, default=128)
    run_parser.add_argument("--alpha-aem", type=int, choices=(0, 1), default=0)
    run_parser.add_argument("--factor", type=int, choices=range(1, 7), default=1)
    run_parser.add_argument("--library", type=Path)
    run_parser.add_argument(
        "--shade-boost-preview", action="store_true",
        help="write a separate PCSX2 Shade Boost preview; never alter replacements",
    )
    run_parser.add_argument("--shade-boost-brightness", type=int, choices=range(1, 101), default=50)
    run_parser.add_argument("--shade-boost-contrast", type=int, choices=range(1, 101), default=50)
    run_parser.add_argument("--shade-boost-saturation", type=int, choices=range(1, 101), default=50)
    run_parser.add_argument("--shade-boost-gamma", type=int, choices=range(1, 101), default=50)
    run_parser.add_argument("--canvas-width", type=int)
    run_parser.add_argument("--canvas-height", type=int)
    run_parser.add_argument("--output-dir", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        manifest = run(args)
        print(json.dumps(manifest, ensure_ascii=False, indent=2))
        return 0
    except (texture.TIM2Error, texture.DecodeError, xbrz.XbrzError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
