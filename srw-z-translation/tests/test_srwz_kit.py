"""Repository-only checks for the self-contained SRW Z HD kit."""
from __future__ import annotations

import hashlib
import sys
import tempfile
import unittest
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
import build_hd_kit as kit  # noqa: E402


class KitTests(unittest.TestCase):
    def test_offline_wheel_checksums_cover_every_wheel(self):
        wheels = PROJECT / "kit" / "wheels"
        listed = {}
        for line in (wheels / "SHA256SUMS").read_text(encoding="ascii").splitlines():
            digest, name = line.split("  ", 1)
            listed[name] = digest
        actual = {path.name for path in wheels.glob("*.whl")}
        self.assertEqual(set(listed), actual)
        self.assertEqual(len(actual), 28)
        self.assertTrue({
            "coloredlogs-15.0.1-py2.py3-none-any.whl",
            "humanfriendly-10.0-py2.py3-none-any.whl",
            "pyreadline3-3.5.4-py3-none-any.whl",
            "sympy-1.14.0-py3-none-any.whl",
            "mpmath-1.3.0-py3-none-any.whl",
        }.issubset(actual))
        for name, expected in listed.items():
            with self.subTest(wheel=name):
                self.assertEqual(hashlib.sha256((wheels / name).read_bytes()).hexdigest(), expected)

    def test_bat_is_crlf_and_uses_offline_wheels(self):
        data = (PROJECT / "kit" / "INSTALUJ_HD.bat").read_bytes()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertIn(b"--no-index", data)
        self.assertIn(b"onnxruntime", data)
        self.assertIn(b"tools\\srwz_final.py", data)
        readme = (PROJECT / "kit" / "README_HD.txt").read_bytes()
        self.assertIn(b"Real-ESRGAN Anime 6B ONNX", readme)
        self.assertIn(b"model/RealESRGAN_ANIME_6B_512x512.onnx", readme)

    def test_bat_offers_iso_file_picker(self):
        bat = (PROJECT / "kit" / "INSTALUJ_HD.bat").read_bytes()
        self.assertIn(b"choose_iso.ps1", bat)
        self.assertIn(b"EnableDelayedExpansion", bat)
        self.assertIn(b"`!PS! -NoProfile", bat)
        self.assertNotIn(b"`%PS% -NoProfile", bat)
        self.assertIn(b"OpenFileDialog", (PROJECT / "kit" / "choose_iso.ps1").read_bytes())
        self.assertNotIn(b"set /p", bat)
        self.assertIn("choose_iso.ps1", kit.KIT_FILES)

    def test_builder_refuses_repository_staging(self):
        with tempfile.TemporaryDirectory() as temporary:
            with self.assertRaises(ValueError):
                kit.build(stage=PROJECT, zip_path=Path(temporary) / "should-not-exist.zip")
        self.assertTrue(PROJECT.is_dir())

    def test_builder_includes_shade_boost_preview_dependency(self):
        self.assertIn("srwz_color.py", kit.TOOL_FILES)
        self.assertTrue((PROJECT / "tools" / "srwz_color.py").is_file())

    def test_builder_and_bat_include_explicit_metadata_support(self):
        self.assertIn("srwz_extras.py", kit.TOOL_FILES)
        self.assertTrue((PROJECT / "tools" / "srwz_extras.py").is_file())
        bat = (PROJECT / "kit" / "INSTALUJ_HD.bat").read_bytes()
        self.assertIn(b"SRWZ_HD_CATEGORY_MAP", bat)
        self.assertIn(b"SRWZ_HD_PALETTE_ASSOCIATIONS", bat)
        batch_source = (PROJECT / "tools" / "srwz_batch.py").read_bytes()
        self.assertIn(b"--category-map", batch_source)
        self.assertIn(b"--palette-associations", batch_source)
        self.assertIn(b"_apply_environment", batch_source)
        self.assertIn(b"tools/srwz_extras.py", (PROJECT / "tools" / "build_hd_kit.py").read_bytes())

    def test_builder_includes_selected_d_model_and_entrypoint(self):
        builder = (PROJECT / "tools" / "build_hd_kit.py").read_bytes()
        self.assertIn(b"srwz_realesrgan.py", builder)
        self.assertIn(b"srwz_final.py", builder)
        self.assertIn(b"model/RealESRGAN_ANIME_6B_512x512.onnx", builder)
        self.assertTrue((PROJECT / "model" / "RealESRGAN_ANIME_6B_512x512.onnx").is_file())


if __name__ == "__main__":
    unittest.main()
