"""Optional PCSX2 Shade Boost previews for SRW Z RGBA candidates.

PCSX2 v2.9.144 applies Shade Boost after the GS scene has been merged, as a
post-processing operation.  It does not alter the RGBA bytes loaded from a PNG
texture replacement.  This module therefore provides a *preview* transform;
it must not be used to bake a display effect into replacement textures unless
the emulator's corresponding post-processing is disabled as well.

The scalar formula follows PCSX2's ``shadeboost`` shader at v2.9.144.  The
CPU preview clamps negative intermediate values and rounds to 8-bit RGBA, so
it is an approximation of a GPU framebuffer, not a runtime validation.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ShadeBoost:
    """PCSX2 Shade Boost settings, using the emulator's 1..100 scale.

    PCSX2 divides each setting by 50 in ``GSDevice::ShadeBoost``; 50 is the
    neutral value for all four controls.  Alpha is deliberately not changed.
    """

    brightness: int = 50
    contrast: int = 50
    saturation: int = 50
    gamma: int = 50

    def __post_init__(self) -> None:
        for name in ("brightness", "contrast", "saturation", "gamma"):
            value = getattr(self, name)
            if isinstance(value, bool) or not isinstance(value, (int, np.integer)):
                raise ValueError(f"Shade Boost {name} must be an integer from 1..100")
            if not 1 <= int(value) <= 100:
                raise ValueError(f"Shade Boost {name} must be from 1..100")

    @property
    def neutral(self) -> bool:
        return (
            self.brightness == 50
            and self.contrast == 50
            and self.saturation == 50
            and self.gamma == 50
        )

    def as_dict(self) -> dict:
        return {
            "algorithm": "PCSX2-ShadeBoost-preview",
            "brightness": int(self.brightness),
            "contrast": int(self.contrast),
            "saturation": int(self.saturation),
            "gamma": int(self.gamma),
            "stage": "post-scale preview only; not applied to replacements",
        }

    def apply(self, rgba: np.ndarray) -> np.ndarray:
        """Return a Shade Boost preview without modifying the input array.

        The input and output are ``(height, width, 4)`` uint8 RGBA arrays.
        Only RGB is transformed; the original alpha bytes are copied exactly.
        """

        array = np.asarray(rgba)
        if array.dtype != np.uint8 or array.ndim != 3 or array.shape[2] != 4:
            raise ValueError("expected an (h, w, 4) uint8 RGBA array")
        if array.shape[0] == 0 or array.shape[1] == 0:
            raise ValueError("image dimensions must be positive")
        if self.neutral:
            return array.copy()

        source = array.astype(np.float32) / np.float32(255.0)
        brightness = np.float32(self.brightness) / np.float32(50.0)
        contrast = np.float32(self.contrast) / np.float32(50.0)
        saturation = np.float32(self.saturation) / np.float32(50.0)
        gamma = np.float32(self.gamma) / np.float32(50.0)
        rgb = source[..., :3]

        # This is the PCSX2 shader's ContrastSaturationBrightness operation:
        # brightness -> luminance saturation -> contrast around 0.5 -> gamma.
        bright = rgb * brightness
        coefficients = np.asarray([0.2125, 0.7154, 0.0721], dtype=np.float32)
        intensity = np.sum(bright * coefficients, axis=-1, keepdims=True)
        saturated = intensity + saturation * (bright - intensity)
        contrasted = np.float32(0.5) + contrast * (saturated - np.float32(0.5))
        # Negative values have no defined 8-bit GPU result.  Clamp them before
        # pow to keep the preview finite, then clamp the final UNORM range.
        corrected = np.power(np.maximum(contrasted, np.float32(0.0)), np.float32(1.0) / gamma)
        corrected = np.clip(corrected, np.float32(0.0), np.float32(1.0))

        result = array.copy()
        result[..., :3] = np.rint(corrected * np.float32(255.0)).astype(np.uint8)
        # result[..., 3] is already an exact copy of the source alpha.
        return result


def preview_from_args(args) -> ShadeBoost | None:
    """Build the optional preview profile from a batch/pipeline Namespace."""

    if not getattr(args, "shade_boost_preview", False):
        return None
    return ShadeBoost(
        brightness=args.shade_boost_brightness,
        contrast=args.shade_boost_contrast,
        saturation=args.shade_boost_saturation,
        gamma=args.shade_boost_gamma,
    )
