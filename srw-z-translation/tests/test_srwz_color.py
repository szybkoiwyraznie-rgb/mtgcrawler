"""Tests for the optional, non-destructive PCSX2 Shade Boost preview."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import srwz_color as color  # noqa: E402


class ShadeBoostTests(unittest.TestCase):
    def test_neutral_profile_is_exact_and_does_not_alias_input(self):
        source = np.asarray(
            [[[0, 1, 2, 0], [50, 100, 150, 77], [255, 254, 253, 128]]],
            dtype=np.uint8,
        )
        before = source.copy()
        result = color.ShadeBoost().apply(source)
        self.assertTrue(np.array_equal(result, source))
        self.assertTrue(np.array_equal(source, before))
        self.assertIsNot(result, source)
        self.assertFalse(np.shares_memory(result, source))

    def test_saturation_formula_preserves_alpha_and_input(self):
        source = np.asarray([[[50, 100, 150, 77]]], dtype=np.uint8)
        before = source.copy()
        result = color.ShadeBoost(saturation=100).apply(source)
        # With brightness/contrast/gamma neutral and saturation=2, the shader
        # formula is 2*RGB - dot(RGB, LumCoeff), independently of this module.
        intensity = 0.2125 * 50 + 0.7154 * 100 + 0.0721 * 150
        expected_rgb = np.rint([2 * 50 - intensity, 2 * 100 - intensity, 2 * 150 - intensity])
        self.assertEqual(result[0, 0, :3].tolist(), expected_rgb.astype(np.uint8).tolist())
        self.assertEqual(int(result[0, 0, 3]), 77)
        self.assertTrue(np.array_equal(source, before))

    def test_non_neutral_preview_changes_rgb_but_not_alpha(self):
        source = np.asarray(
            [[[20, 80, 160, 0], [200, 120, 40, 255]]], dtype=np.uint8
        )
        result = color.ShadeBoost(brightness=60, contrast=55, saturation=75, gamma=45).apply(source)
        self.assertEqual(result[..., 3].tolist(), source[..., 3].tolist())
        self.assertFalse(np.array_equal(result[..., :3], source[..., :3]))
        self.assertEqual(result.dtype, np.uint8)

    def test_invalid_settings_and_shapes_are_rejected(self):
        for kwargs in ({"brightness": 0}, {"contrast": 101}, {"saturation": True}, {"gamma": 1.5}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                color.ShadeBoost(**kwargs)
        with self.assertRaises(ValueError):
            color.ShadeBoost().apply(np.zeros((2, 2, 3), dtype=np.uint8))
        with self.assertRaises(ValueError):
            color.ShadeBoost().apply(np.zeros((0, 2, 4), dtype=np.uint8))


if __name__ == "__main__":
    unittest.main()
