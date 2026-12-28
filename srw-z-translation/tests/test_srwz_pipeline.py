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
from unittest import mock

import numpy as np
import xxhash

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import srwz_texture as st  # noqa: E402
import srwz_pipeline as pipeline  # noqa: E402
import xbrz  # noqa: E402

TEST_BUILD = PROJECT / "local" / "test-build" / "xbrz"
TEST_TMP = PROJECT / "local" / "test-tmp"


def make_tim2(psm: int = st.PSMT4, width: int = 32, height: int = 16,
              tbw: int = 2, image: bytes | None = None,
              clut: bytes | None = None, tbp0: int = 0,
              tw: int | None = None, th: int | None = None,
              mip: int = 1) -> bytes:
    """Build a small synthetic TIM2 record for any implemented PSM."""

    if psm in (st.PSMT4, st.PSMT4HL, st.PSMT4HH):
        image_type, clut_type, entries = 4, 1, 16
        count = width * height
        if width & 1:
            raise ValueError("synthetic 4-bit rows must have even width")
        if image is None:
            image = bytes((i * 7 + 3) & 0xFF for i in range((count + 1) // 2))
        if clut is None:
            clut = struct.pack("<16H", *[(i * 0x421 + 0x8000) & 0xFFFF for i in range(16)])
    elif psm in (st.PSMT8, st.PSMT8H):
        image_type, clut_type, entries = 5, 3, 256
        if image is None:
            image = bytes((i * 7 + 3) & 0xFF for i in range(width * height))
        if clut is None:
            clut = b"".join(struct.pack("<I", 0x80000000 | i) for i in range(256))
    elif psm in (st.PSMCT16, st.PSMCT24, st.PSMCT32):
        image_type = {st.PSMCT16: 1, st.PSMCT24: 2, st.PSMCT32: 3}[psm]
        clut_type, entries = 0, 0
        if image is None:
            if psm == st.PSMCT16:
                image = b"".join(struct.pack("<H", (i * 0x421 + 0x8000) & 0xFFFF)
                                 for i in range(width * height))
            elif psm == st.PSMCT24:
                image = bytes((i * 13 + 1) & 0xFF for i in range(width * height * 3))
            else:
                image = b"".join(struct.pack("<I", 0x80000000 | (i * 0x010203))
                                 for i in range(width * height))
        if clut is None:
            clut = b""
    else:
        raise ValueError(f"test builder does not support PSM {psm}")
    tw = width.bit_length() - 1 if tw is None else tw
    th = height.bit_length() - 1 if th is None else th
    tex0 = tbp0 | tbw << 14 | psm << 20 | tw << 26 | th << 30
    total = 48 + len(image) + len(clut)
    picture = (
        struct.pack("<III", total, len(clut), len(image))
        + struct.pack("<HH", 48, entries)
        + struct.pack("<BBBB", 0, mip, clut_type, image_type)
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
        unsupported_alignment = bytearray(blob)
        unsupported_alignment[5] = 1
        with self.assertRaises(st.TIM2Error):
            st.parse_tim2(bytes(unsupported_alignment))
        wrong_total = bytearray(blob)
        struct.pack_into("<I", wrong_total, 16, struct.unpack_from("<I", wrong_total, 16)[0] + 1)
        with self.assertRaises(st.TIM2Error):
            st.parse_tim2(bytes(wrong_total))

    def test_mipmap_header_offsets_are_structural_but_decoding_is_explicit(self):
        blob = bytearray(make_tim2(st.PSMCT32, 4, 4, tbw=4))
        blob[16 + 17] = 2  # MipMapCount in the picture header
        blob[16 + 48:16 + 48] = b"\0" * 48
        struct.pack_into("<I", blob, 16, struct.unpack_from("<I", blob, 16)[0] + 48)
        picture = st.parse_tim2(bytes(blob))[0]
        self.assertEqual(picture["mip_header_size"], 48)
        self.assertEqual(picture["img_off"], 16 + 48 + 48)
        self.assertEqual(len(picture["mip_sizes"]), 8)
        with self.assertRaises(st.UnsupportedError):
            st.decode_direct(picture, bytes(blob))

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

    def test_partial_blocks_use_expanded_indices(self):
        for psm, width, height, expected in (
            (st.PSMT4, 16, 16, "2a1363d18856c143"),
            (st.PSMT4, 32, 8, "2a1363d18856c143"),
            (st.PSMT8, 8, 8, "287eb1fa9e4be2c1"),
            (st.PSMT8, 16, 8, "67425a03650261bf"),
        ):
            with self.subTest(psm=psm, width=width, height=height):
                blob = make_tim2(psm, width, height)
                picture = st.parse_tim2(blob)[0]
                self.assertEqual(st.gs_hash(picture, blob), expected)

    def test_expanded_indexed_hash_matches_independent_pixel_stream(self):
        for psm, width, height in (
            (st.PSMT4, 16, 16),
            (st.PSMT8, 8, 8),
            (st.PSMT8H, 8, 8),
            (st.PSMT4HL, 8, 8),
            (st.PSMT4HH, 8, 8),
        ):
            with self.subTest(psm=psm):
                blob = make_tim2(psm, width, height, tbw=4)
                picture = st.parse_tim2(blob)[0]
                raw = blob[picture["img_off"]:picture["img_off"] + picture["img_sz"]]
                if psm in (st.PSMT4, st.PSMT4HL, st.PSMT4HH):
                    expected = bytes(value for byte in raw for value in (byte & 15, byte >> 4))
                    expected = expected[:width * height]
                else:
                    expected = raw[:width * height]
                # PCSX2's rtxP path hashes one visible index byte per pixel,
                # in row order, rather than hashing padded GS blocks.
                expected_hash = f"{xxhash.xxh3_64(expected).intdigest():x}"
                self.assertEqual(st.gs_hash(picture, blob), expected_hash)

    def test_high_formats_use_expanded_indices(self):
        for psm, width, height, expected in (
            (st.PSMT8H, 16, 16, "3c38817f6d79c0da"),
            (st.PSMT4HL, 32, 16, "c9119cd5fe91a179"),
            (st.PSMT4HH, 32, 16, "c9119cd5fe91a179"),
        ):
            with self.subTest(psm=psm):
                blob = make_tim2(psm, width, height, tbw=4)
                picture = st.parse_tim2(blob)[0]
                self.assertEqual(st.gs_hash(picture, blob), expected)
                self.assertEqual(st.indexed_indices(picture, blob).shape, (height, width))

    def test_direct_color_preview_and_hash(self):
        alpha = st.AlphaMode(7, 129, 1)
        for psm, width, height, expected_hash in (
            (st.PSMCT32, 4, 4, "7d7d9afe137086f8"),
            (st.PSMCT24, 8, 8, "9aac7c67e9bd8c5e"),
            (st.PSMCT16, 16, 8, "afd4dd9605e42b01"),
        ):
            with self.subTest(psm=psm):
                blob = make_tim2(psm, width, height, tbw=4)
                picture = st.parse_tim2(blob)[0]
                raw = blob[picture["img_off"]:picture["img_off"] + picture["img_sz"]]
                if psm == st.PSMCT32:
                    expected = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 4).copy()
                    actual_hash = st.gs_hash(picture, blob)
                else:
                    pixels = []
                    if psm == st.PSMCT24:
                        values = [raw[i] | raw[i + 1] << 8 | raw[i + 2] << 16
                                  for i in range(0, len(raw), 3)]
                        for value in values:
                            pixels.append((value & 0xFF, (value >> 8) & 0xFF,
                                           (value >> 16) & 0xFF, 0 if value == 0 else 7))
                    else:
                        values = struct.unpack(f"<{width * height}H", raw)
                        for value in values:
                            a = 129 if value & 0x8000 else (0 if value == 0 else 7)
                            pixels.append(((value & 0x1F) << 3,
                                           ((value >> 5) & 0x1F) << 3,
                                           ((value >> 10) & 0x1F) << 3, a))
                    expected = np.asarray(pixels, dtype=np.uint8).reshape(height, width, 4)
                    actual_hash = st.gs_hash(picture, blob, alpha=alpha)
                self.assertTrue(np.array_equal(st.decode_rgba(picture, blob, alpha=alpha), expected))
                self.assertEqual(actual_hash, expected_hash)
                independent_hash = f"{xxhash.xxh3_64(np.ascontiguousarray(expected).tobytes()).intdigest():x}"
                self.assertEqual(actual_hash, independent_hash)

    def test_16_and_32_bit_swizzle_golden(self):
        blob32 = make_tim2(st.PSMCT32, 16, 16, tbw=4, tbp0=3)
        picture32 = st.parse_tim2(blob32)[0]
        self.assertEqual(st.gs_hash(picture32, blob32), "ed0cc31e77acea9a")
        layout32 = st.GsLayout(32)
        self.assertEqual([int(layout32.pa(x, y, 3, 4)) for x, y in
                          ((0, 0), (1, 0), (0, 1), (7, 7), (15, 15))],
                         [192, 193, 194, 255, 447])
        self.assertEqual(layout32.block_numbers(16, 16, 3, 4), [3, 4, 5, 6])

        blob16 = make_tim2(st.PSMCT16, 32, 16, tbw=4, tbp0=5)
        layout16 = st.GsLayout(16)
        self.assertEqual([int(layout16.pa(x, y, 5, 4)) for x, y in
                          ((0, 0), (1, 0), (0, 1), (7, 7), (31, 15))],
                         [640, 642, 644, 766, 1151])
        self.assertEqual(layout16.block_numbers(32, 16, 5, 4), [5, 7, 6, 8])

    def test_unsupported_formats_and_invalid_payloads_are_rejected(self):
        blob = make_tim2()
        picture = st.parse_tim2(blob)[0]
        with self.assertRaises(st.UnsupportedError):
            st.indexed_indices(dict(picture, psm=63), blob)
        with self.assertRaises(st.UnsupportedError):
            st.gs_hash(dict(picture, psm=63), blob)
        with self.assertRaises(st.UnsupportedError):
            st.indexed_indices(dict(picture, img_type=5), blob)
        with self.assertRaises(st.DecodeError):
            st.indexed_indices(dict(picture, img_sz=picture["img_sz"] - 1), blob)
        with self.assertRaises(st.UnsupportedError):
            st.indexed_indices(dict(picture, w=15), blob)
        for mip in (0, 2):
            with self.subTest(mip=mip):
                with self.assertRaises(st.UnsupportedError):
                    st.indexed_indices(dict(picture, mip=mip), blob)
                with self.assertRaises(st.UnsupportedError):
                    st.gs_hash(dict(picture, mip=mip), blob)

        mismatch = make_tim2(st.PSMCT32, 4, 4, tw=5, th=5)
        with self.assertRaises(st.UnsupportedError):
            st.gs_hash(st.parse_tim2(mismatch)[0], mismatch)
        for psm in (st.PSMCT16, st.PSMCT24):
            direct = make_tim2(psm, 8, 8)
            with self.assertRaises(st.DecodeError):
                st.gs_hash(st.parse_tim2(direct)[0], direct)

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
        alpha = st.AlphaMode(1, 128, 1)
        # Indexed names clear TEXA in PCSX2's hash key, even if a caller
        # supplied an alpha assumption for the preview.
        self.assertEqual(st.replacement_name("1", "2", picture, alpha=alpha),
                         "1-2-00002214.png")
        for psm, suffix in ((st.PSMCT16, "8080a202"), (st.PSMCT24, "8080a201")):
            with self.subTest(psm=psm):
                direct = dict(picture, psm=psm)
                # Direct-color names contain TEXA and no CLUT hash.
                self.assertEqual(st.replacement_name("1", "2", direct, alpha=alpha),
                                 f"1-{suffix}.png")
        direct32 = dict(picture, psm=st.PSMCT32)
        self.assertEqual(st.replacement_name("1", "2", direct32, alpha=alpha),
                         "1-00002200.png")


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

    def test_source_build_is_executable(self):
        TEST_TMP.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as temporary:
            library = xbrz.build_library(Path(temporary) / "xbrz", force=True)
            self.assertTrue(library.is_file())
            result = xbrz.scale_rgba(
                np.array([[[255, 0, 0, 255]]], dtype=np.uint8), 2, library
            )
            self.assertEqual(result.shape, (2, 2, 4))

    def test_current_local_library_does_not_enter_rebuild_path(self):
        TEST_TMP.mkdir(parents=True, exist_ok=True)
        with tempfile.TemporaryDirectory(dir=TEST_TMP) as temporary:
            library = Path(temporary) / xbrz.LIBRARY_NAME
            library.write_bytes(b"test placeholder; CDLL is mocked")
            with (
                mock.patch.object(xbrz, "DEFAULT_LIBRARY", library),
                mock.patch.object(xbrz, "bundled_library", return_value=None),
                mock.patch.object(xbrz, "_library_is_current", return_value=True),
                mock.patch.object(xbrz, "build_library") as build,
                mock.patch.object(xbrz.ctypes, "CDLL") as cdll,
            ):
                xbrz._load_library()
                xbrz._load_library()
                build.assert_not_called()
                cdll.assert_called_once_with(str(library))
                self.assertEqual(cdll.call_count, 1)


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

    def test_direct_color_pipeline_does_not_require_a_palette(self):
        self.source.write_bytes(make_tim2(st.PSMCT32, 4, 4))
        output = self.root / "direct-out"
        argv = ["run", "--image", str(self.source), "--image-offset", "0",
                "--output-dir", str(output), "--factor", "1"]
        with contextlib.redirect_stdout(io.StringIO()):
            status = pipeline.main(argv)
        self.assertEqual(status, 0)
        import json
        manifest = json.loads((output / "manifest.json").read_text())
        self.assertFalse(manifest["palette"]["used"])
        from PIL import Image
        with Image.open(output / "original.png") as image:
            self.assertEqual(image.size, (4, 4))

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

    def test_shade_boost_preview_is_separate_from_raw_xbrz(self):
        # Use direct color here: the default synthetic PSMT4 palette is
        # intentionally grayscale and cannot demonstrate a saturation change.
        self.source.write_bytes(make_tim2(st.PSMCT32, 4, 4))
        output = self.root / "color-out"
        argv = [
            "run", "--image", str(self.source), "--image-offset", "0",
            "--output-dir", str(output), "--factor", "2",
            "--shade-boost-preview", "--shade-boost-saturation", "100",
        ]
        with contextlib.redirect_stdout(io.StringIO()):
            status = pipeline.main(argv)
        self.assertEqual(status, 0)
        import json
        from PIL import Image
        manifest = json.loads((output / "manifest.json").read_text())
        with Image.open(output / "original.png") as original, Image.open(output / "xbrz_x2.png") as raw_hd, Image.open(output / "shadeboost_preview.png") as preview:
            self.assertEqual(original.size, (4, 4))
            self.assertEqual(raw_hd.size, (8, 8))
            self.assertEqual(preview.size, raw_hd.size)
            self.assertFalse(np.array_equal(np.asarray(preview), np.asarray(raw_hd)))
            self.assertTrue(np.array_equal(
                np.asarray(preview)[..., 3], np.asarray(raw_hd)[..., 3]
            ))
        self.assertEqual(manifest["scale"]["algorithm"], "xBRZ")
        self.assertEqual(manifest["color_preview"]["algorithm"], "PCSX2-ShadeBoost-preview")
        self.assertEqual(manifest["color_preview"]["saturation"], 100)
        self.assertIn("not applied to replacements", manifest["color_preview"]["stage"])


if __name__ == "__main__":
    unittest.main()
