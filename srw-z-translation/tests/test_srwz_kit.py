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
        self.assertEqual(len(actual), 15)
        for name, expected in listed.items():
            with self.subTest(wheel=name):
                self.assertEqual(hashlib.sha256((wheels / name).read_bytes()).hexdigest(), expected)

    def test_bat_is_crlf_and_uses_offline_wheels(self):
        data = (PROJECT / "kit" / "INSTALUJ_HD.bat").read_bytes()
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        self.assertIn(b"--no-index", data)
        self.assertIn(b"bin/libsrwz_xbrz.dll", (PROJECT / "kit" / "README_HD.txt").read_bytes())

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


if __name__ == "__main__":
    unittest.main()
