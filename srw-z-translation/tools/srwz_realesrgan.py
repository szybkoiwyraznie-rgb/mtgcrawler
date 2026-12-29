"""Selected SRW Z upscaler D: Real-ESRGAN Anime 6B ONNX.

RGB is inferred by ONNX Runtime; source alpha is resized independently with
Lanczos.  The exported model has a fixed 512x512 RGB input and a 2048x2048
output.  Exact 512x512 images use that reviewed path directly.  Other images
use bounded tiles with context and reflect/edge padding, followed by cropping
back to exactly 4x the source dimensions.  Optional target-width output is a
final Lanczos resize which preserves the source aspect ratio.

No candidate generation, network access, or silent fallback to another scaler
is performed here.
"""
from __future__ import annotations

import hashlib
from pathlib import Path
from typing import Any

import numpy as np

MODEL_NAME = "RealESRGAN_ANIME_6B_512x512.onnx"
MODEL_SHA256 = "497d31b68ab348dc64e2319791f87d06f1d7548c61d7058b51aaafa4950818a7"
MODEL_INPUT = 512
MODEL_SCALE = 4
DEFAULT_MODEL = Path(__file__).resolve().parents[1] / "model" / MODEL_NAME


class RealESRGANError(RuntimeError):
    """The selected model cannot be loaded or applied safely."""


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _resize_channel(channel: np.ndarray, size: tuple[int, int]) -> np.ndarray:
    from PIL import Image

    return np.asarray(
        Image.fromarray(channel).resize(size, Image.Resampling.LANCZOS)
    )


class RealESRGAN:
    """Lazy, reusable ONNX Runtime session for the selected D model."""

    def __init__(self, model_path: str | Path | None = None, *, session: Any = None):
        self.model_path = Path(model_path) if model_path is not None else DEFAULT_MODEL
        self.model_sha256 = MODEL_SHA256
        self._session = session
        if session is None:
            if not self.model_path.is_file():
                raise RealESRGANError(f"selected D model is missing: {self.model_path}")
            actual = _sha256(self.model_path)
            if actual != MODEL_SHA256:
                raise RealESRGANError(
                    f"selected D model SHA-256 mismatch: expected {MODEL_SHA256}, got {actual}"
                )

    @property
    def session(self) -> Any:
        if self._session is None:
            try:
                import onnxruntime as ort
            except ImportError as exc:
                raise RealESRGANError(
                    "ONNX Runtime is not installed; use the offline wheels in the installer"
                ) from exc
            try:
                # A single CPU worker and no CPU memory arena avoid the
                # multi-gigabyte arena growth observed with this fixed-shape
                # model.  Keep mem-reuse enabled: disabling it is slower
                # without reducing the measured peak further.
                options = ort.SessionOptions()
                options.intra_op_num_threads = 1
                options.inter_op_num_threads = 1
                options.enable_cpu_mem_arena = False
                options.enable_mem_pattern = False
                self._session = ort.InferenceSession(
                    str(self.model_path), sess_options=options,
                    providers=["CPUExecutionProvider"],
                )
            except Exception as exc:
                raise RealESRGANError(f"cannot load selected D model: {exc}") from exc
        return self._session

    def _infer_rgb(self, rgb: np.ndarray) -> np.ndarray:
        """Run one exactly 512x512 RGB tile and return its 2048x2048 RGB tile."""

        if rgb.shape != (MODEL_INPUT, MODEL_INPUT, 3):
            raise RealESRGANError(f"model tile must be 512x512 RGB, got {rgb.shape}")
        session = self.session
        inputs = session.get_inputs()
        if len(inputs) != 1:
            raise RealESRGANError("selected D model must have exactly one input")
        input_type = getattr(inputs[0], "type", "tensor(float16)")
        if input_type != "tensor(float16)":
            raise RealESRGANError(f"selected D model has unexpected input type: {input_type}")
        # Keep the normalization and conversion used by the reviewed 512 path.
        tensor = (rgb.astype(np.float32) / 255.0).transpose(2, 0, 1)[None].astype(np.float16)
        try:
            output = session.run(None, {inputs[0].name: tensor})[0]
        except Exception as exc:
            raise RealESRGANError(f"ONNX inference failed: {exc}") from exc
        output = np.asarray(output)
        if output.ndim != 4 or output.shape[0] != 1 or output.shape[1] != 3:
            raise RealESRGANError(f"unexpected D output shape: {output.shape}")
        if output.shape[2:] != (MODEL_INPUT * MODEL_SCALE, MODEL_INPUT * MODEL_SCALE):
            raise RealESRGANError(f"unexpected D output dimensions: {output.shape[2:]}")
        rgb_out = output[0].transpose(1, 2, 0).astype(np.float32)
        # Verified conversion for this model: round, then clip, then uint8.
        return np.clip(np.rint(rgb_out * 255.0), 0, 255).astype(np.uint8)

    @staticmethod
    def _padded_tile(rgb: np.ndarray) -> np.ndarray:
        """Pad a context tile to 512x512 without introducing a white border."""

        if rgb.shape == (MODEL_INPUT, MODEL_INPUT, 3):
            return rgb
        height, width = rgb.shape[:2]
        if not (0 < height <= MODEL_INPUT and 0 < width <= MODEL_INPUT):
            raise RealESRGANError(f"context tile exceeds model input: {rgb.shape}")
        mode = "reflect" if height > 1 and width > 1 else "edge"
        return np.pad(
            rgb,
            ((0, MODEL_INPUT - height), (0, MODEL_INPUT - width), (0, 0)),
            mode=mode,
        )

    def _upscale_rgb(self, rgb: np.ndarray) -> np.ndarray:
        height, width = rgb.shape[:2]
        if width == MODEL_INPUT and height == MODEL_INPUT:
            return self._infer_rgb(rgb)

        # A single padded tile is both simpler and more coherent for textures
        # which fit in the model input.  Crop only the source's 4x region.
        if width <= MODEL_INPUT and height <= MODEL_INPUT:
            tile_out = self._infer_rgb(self._padded_tile(rgb))
            return tile_out[: height * MODEL_SCALE, : width * MODEL_SCALE].copy()

        # For larger images, 384-pixel cores plus 64 pixels of context on each
        # side fit within the fixed model input.  Only the core is copied;
        # overlap/context prevents hard tile seams.
        core_size = 384
        context = 64
        output = np.zeros((height * MODEL_SCALE, width * MODEL_SCALE, 3), dtype=np.uint8)
        for core_y in range(0, height, core_size):
            core_y1 = min(height, core_y + core_size)
            for core_x in range(0, width, core_size):
                core_x1 = min(width, core_x + core_size)
                context_x0 = max(0, core_x - context)
                context_y0 = max(0, core_y - context)
                context_x1 = min(width, core_x1 + context)
                context_y1 = min(height, core_y1 + context)
                tile = rgb[context_y0:context_y1, context_x0:context_x1]
                tile_out = self._infer_rgb(self._padded_tile(tile))
                left = (core_x - context_x0) * MODEL_SCALE
                top = (core_y - context_y0) * MODEL_SCALE
                core_w = (core_x1 - core_x) * MODEL_SCALE
                core_h = (core_y1 - core_y) * MODEL_SCALE
                output[
                    core_y * MODEL_SCALE : core_y1 * MODEL_SCALE,
                    core_x * MODEL_SCALE : core_x1 * MODEL_SCALE,
                ] = tile_out[top : top + core_h, left : left + core_w]
        return output

    def upscale(
        self, rgba: np.ndarray, *, target_width: int | None = None
    ) -> tuple[np.ndarray, dict]:
        """Return D-upscaled RGBA and a machine-readable provenance record.

        ``target_width=3840`` performs a final Lanczos resize of the D RGB
        result while preserving aspect ratio.  Alpha is always resized directly
        from the original alpha channel to the requested final dimensions.
        """

        rgba = np.asarray(rgba)
        if rgba.ndim != 3 or rgba.shape[2] != 4 or rgba.dtype != np.uint8:
            raise RealESRGANError("D input must be an HxWx4 uint8 RGBA array")
        height, width = rgba.shape[:2]
        if width < 1 or height < 1:
            raise RealESRGANError("D input dimensions must be positive")
        if target_width is not None and (
            not isinstance(target_width, int) or isinstance(target_width, bool) or target_width <= 0
        ):
            raise RealESRGANError("target width must be a positive integer")

        scaled_rgb = self._upscale_rgb(rgba[..., :3])
        scaled_size = (width * MODEL_SCALE, height * MODEL_SCALE)
        final_size = scaled_size
        target_mode = "native-x4"
        if target_width is not None:
            target_height = max(1, int(round(height * target_width / width)))
            final_size = (target_width, target_height)
            scaled_rgb = _resize_channel(scaled_rgb, final_size)
            target_mode = "4k-width-lanczos"
        alpha = _resize_channel(rgba[..., 3], final_size)
        scaled = np.dstack((scaled_rgb, alpha)).astype(np.uint8, copy=False)
        if (width, height) == (MODEL_INPUT, MODEL_INPUT):
            tiling = "exact 512x512 path"
        elif width <= MODEL_INPUT and height <= MODEL_INPUT:
            tiling = "single padded 512x512 tile; reflect/edge padding"
        else:
            tiling = "384px cores with 64px context; reflect/edge padding"
        metadata = {
            "algorithm": "Real-ESRGAN Anime 6B ONNX",
            "model": MODEL_NAME,
            "model_sha256": MODEL_SHA256,
            "factor": MODEL_SCALE,
            "source_dimensions": [width, height],
            "scaled_dimensions": [scaled_size[0], scaled_size[1]],
            "dimensions": [final_size[0], final_size[1]],
            "alpha": "direct Lanczos resize of the original alpha channel",
            "target_mode": target_mode,
            "tiling": tiling,
        }
        return scaled, metadata


def upscale_rgba(
    rgba: np.ndarray, *, model_path: str | Path | None = None, target_width: int | None = None
) -> tuple[np.ndarray, dict]:
    """Convenience API for callers that do not need to retain a session."""

    return RealESRGAN(model_path).upscale(rgba, target_width=target_width)
