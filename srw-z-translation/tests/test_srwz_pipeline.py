"""Synthetic tests for the SRW Z texture pipeline; no game files are used."""
from __future__ import annotations

import contextlib
import hashlib
import io
import struct
import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import srwz_texture as st  # noqa: E402
import srwz_pipeline as pipeline  # noqa: E402
import xbrz  # noqa: E402

TEST_BUILD = PROJECT / "local" / "test-build" / "xbrz"
TEST_TMP = PROJECT / "local" / "test-tmp"


def make_tim2(psm: int = st.PSMT4, width: int = 32, height: int = 16,
              tbw: int = 2, image: bytes | None = None,
              clut: bytes | None = None) -> bytes:
    """Build one small, structurally valid TIM2 record for tests."""

    if psm == st.PSMT4:
        image_type, clut_type, entries = 4, 1, 16
        if image is None:
            image = bytes((i * 7 + 3) & 0xFF for i in range(width * height // 2))
        if clut is None:
            clut = struct.pack("<16H", *[(i * 0x421 + 0x8000) & 0xFFFF for i in range(16)])
    elif psm == st.PSMT8:
        image_type, clut_type, entries = 5, 3, 256
        if image is None:
            image = bytes((i * 7 + 3) & 0xFF for i in range(width * height))
        if clut is None:
            clut = b"".join(struct.pack("<I", 0x80000000 | i) for i in range(256))
    else:
        raise ValueError("test builder supports indexed pictures only")
    tw = width.bit_length() - 1
    th = height.bit_length() - 1
    tex0 = tbw << 14 | psm << 20 | tw << 26 | th << 30
    total = 48 + len(image) + len(clut)
    picture = (
        struct.pack("<III", total, len(clut), len(image))
        + struct.pack("<HH", 48, entries)
        + struct.pack("<BBBB", 0, 0, clut_type, image_type)
        + struct.pack("<HH", width, height)
        + struct.pack("<Q", tex0) + struct.pack("<Q", 0)
        + struct.pack("<II", 0, 0)
    )
    assert len(picture) == 48
    return b"TIM2" + struct.pack("<BBH", 4, 0, 1) + b"\0" * 8 + picture + image + clut


def test_library() -> Path:
    TEST_TMP.mkdir(parents=True, exist_ok=True)
    return xbrz.build_library(TEST_BUILD)


class TextureTests(unittest.TestCase):
    def test_parse_and_low_nibble_first_indices(self):
        blob = make_tim2()
        picture = st.parse_tim2(blob)[0]
        self.assertEqual((picture["w"], picture["h"], picture["psm"]), (32, 16, 20))
        indices = st.indexed_indices(picture, blob)
        self.assertEqual(indices.shape, (16, 32))
        self.assertEqual(indices.flat[:4].tolist(), [3, 0, 10, 0])
        self.assertEqual(len(st.find_tim2(b"prefix" + blob)), 1)

    def test_malformed_tim2_is_rejected(self):
        with self.assertRaises(st.TIM2Error):
            st.parse_tim2(b"not a tim2")
        blob = make_tim2()
        with self.assertRaises(st.TIM2Error):
            st.parse_tim2(blob[:-1])

    def test_gs_hash_regressions_and_block_size(self):
        for psm, width, height, expected in (
            (st.PSMT4, 32, 16, "71ee8f8e9d29e06b"),
            (st.PSMT8, 16, 16, "2530f7e8f17c7e16"),
        ):
            blob = make_tim2(psm, width, height)
            picture = st.parse_tim2(blob)[0]
            stream, _memory, blocks = st.GsLayout(4 if psm == st.PSMT4 else 8).reconstruct(picture, blob)
            self.assertEqual(len(stream), 256)
            self.assertEqual(len(blocks), 1)
            self.assertEqual(st.gs_hash(picture, blob), expected)

    def test_partial_blocks_and_other_psms_are_not_guessed(self):
        blob = make_tim2(st.PSMT4, 16, 16)
        picture = st.parse_tim2(blob)[0]
        with self.assertRaises(st.UnsupportedError):
            st.gs_hash(picture, blob)
        picture = dict(picture, psm=36)
        with self.assertRaises(st.UnsupportedError):
            st.indexed_indices(picture, blob)
        with self.assertRaises(st.UnsupportedError):
            st.gs_hash(picture, blob)

    def test_cross_record_palette_is_explicit(self):
        zero_clut = struct.pack("<16H", *([0] * 16))
        first = make_tim2(clut=zero_clut)
        second = make_tim2()
        combined = first + second
        image = st.parse_tim2(combined, 0)[0]
        palette = st.parse_tim2(combined, len(first))[0]
        alpha = st.AlphaMode(128, 128, 0)
        actual = st.decode_indexed(image, combined, palette, combined, alpha=alpha,
                                   entries=16, permutation="none")
        expected = st.palette_rgba(palette, combined, alpha=alpha,
                                   entries=16, permutation="none")[st.indexed_indices(image, combined)]
        self.assertTrue(np.array_equal(actual, expected))
        same_record = st.decode_indexed(image, combined, alpha=alpha,
                                        entries=16, permutation="none")
        self.assertFalse(np.array_equal(actual, same_record))

    def test_t32_permutation_is_named_and_16_entry_default_fails(self):
        blob = make_tim2(st.PSMT8, 16, 16,
                         clut=b"".join(struct.pack("<I", i) for i in range(256)))
        picture = st.parse_tim2(blob)[0]
        raw = st.palette_rgba(picture, blob, entries=256, permutation="none")
        permuted = st.palette_rgba(picture, blob, entries=256, permutation="tested-256")
        expected_indices = st.tested_t32_permutation()
        self.assertTrue(np.array_equal(permuted, raw[expected_indices]))
        self.assertTrue(np.array_equal(st.palette_rgba(picture, blob, entries=256), permuted))
        four_bit_blob = make_tim2(clut=b"".join(struct.pack("<I", i) for i in range(16)))
        four_bit = dict(st.parse_tim2(four_bit_blob)[0], clut_type=3, clut_sz=64)
        with self.assertRaises(st.UnsupportedError):
            st.palette_rgba(four_bit, four_bit_blob, entries=16)
        selected = st.palette_rgba(four_bit, four_bit_blob, entries=16,
                                   permutation="pcsx2-t32i4")
        self.assertEqual(selected.shape, (16, 4))

    def test_alpha_expansion_is_explicit(self):
        rgba = st.expand16(np.array([0, 0x8000, 1], dtype=np.uint16),
                           st.AlphaMode(7, 129, 1))
        self.assertEqual(rgba[:, 3].tolist(), [0, 129, 7])
        self.assertEqual(rgba[2, :3].tolist(), [8, 0, 0])

    def test_replacement_name_formats_and_bit14(self):
        picture = dict(st.parse_tim2(make_tim2())[0], tw=8, th=8)
        self.assertEqual(
            st.replacement_name("6afb41d7cc8e9a20", "36f2d5094877f186", picture, unused0=1),
            "6afb41d7cc8e9a20-36f2d5094877f186-00006214.png")
        self.assertEqual(
            st.replacement_name("0a449ad5805b3bb2", None, picture),
            "a449ad5805b3bb2-00002214.png")
        alpha_name = st.replacement_name("1", "2", picture,
                                         alpha=st.AlphaMode(1, 128, 1))
        self.assertTrue(alpha_name.endswith("-8080a214.png"))


class XbrzTests(unittest.TestCase):
    def test_golden_rgba_scaling_and_channel_order(self):
        library = test_library()
        rgba = np.array([
            [255, 0, 0, 255], [0, 255, 0, 255], [0, 0, 255, 255], [255, 255, 255, 255],
            [10, 20, 30, 255], [40, 50, 60, 255], [70, 80, 90, 255], [100, 110, 120, 255],
            [130, 140, 150, 255], [160, 170, 180, 255], [190, 200, 210, 255], [220, 230, 240, 255],
            [1, 2, 3, 255], [4, 5, 6, 255], [7, 8, 9, 255], [10, 11, 12, 255],
        ], dtype=np.uint8).reshape(4, 4, 4)
        result = xbrz.scale_rgba(rgba, 2, library)
        self.assertEqual(result.shape, (8, 8, 4))
        # Generated by a direct C++ call to xbrz::scale with explicit ARGB
        # pixels, independently of the Python ctypes adapter.
        self.assertEqual(hashlib.sha256(result.tobytes()).hexdigest(),
                         "18eee77e4859351efb13a55165fb8b68f39f0786ab2223c93d466539dd648b56")
        red = xbrz.scale_rgba(np.array([[[255, 0, 0, 255]]], dtype=np.uint8), 2, library)
        self.assertEqual(red[0, 0, :3].tolist(), [255, 0, 0])

    def test_invalid_input_is_rejected(self):
        with self.assertRaises(ValueError):
            xbrz.scale_rgba(np.zeros((2, 2, 3), dtype=np.uint8), 2)
        with self.assertRaises(ValueError):
            xbrz.scale_rgba(np.zeros((2, 2, 4), dtype=np.uint8), 1)


class PipelineTests(unittest.TestCase):
    def setUp(self):
        TEST_TMP.mkdir(parents=True, exist_ok=True)
        self.temp = tempfile.TemporaryDirectory(dir=TEST_TMP)
        self.root = Path(self.temp.name)
        self.source = self.root / "KvMData.bin"
        self.source.write_bytes(make_tim2())

    def tearDown(self):
        self.temp.cleanup()

    def invoke(self, *extra):
        output = self.root / "out"
        argv = ["run", "--image", str(self.source), "--image-offset", "0",
                "--palette", str(self.source), "--palette-offset", "0",
                "--output-dir", str(output), *extra]
        with contextlib.redirect_stdout(io.StringIO()):
            status = pipeline.main(argv)
        self.assertEqual(status, 0)
        return output

    def test_factor_one_writes_original_and_manifest(self):
        output = self.invoke("--factor", "1")
        self.assertTrue((output / "original.png").is_file())
        import json
        manifest = json.loads((output / "manifest.json").read_text())
        self.assertEqual(manifest["scale"]["algorithm"], "none")
        self.assertEqual(manifest["original"]["dimensions"], [32, 16])
        self.assertIn("candidate", manifest["status"])

    def test_xbrz_and_transparent_canvas(self):
        output = self.invoke("--factor", "2", "--canvas-width", "100", "--canvas-height", "40")
        from PIL import Image
        with Image.open(output / "canvas.png") as image:
            self.assertEqual(image.size, (100, 40))
            self.assertEqual(image.getpixel((99, 39))[3], 0)
        import json
        manifest = json.loads((output / "manifest.json").read_text())
        self.assertEqual(manifest["scale"]["algorithm"], "xBRZ")
        self.assertEqual(manifest["scale"]["dimensions"], [64, 32])
        self.assertEqual(manifest["canvas"]["padding"], "transparent right/bottom; no resampling")


if __name__ == "__main__":
    unittest.main()
