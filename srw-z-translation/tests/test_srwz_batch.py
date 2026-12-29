"""End-to-end synthetic tests for the SRW Z batch/ISO texture kit."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
sys.path.insert(0, str(PROJECT / "tests"))
import srwz_batch as batch  # noqa: E402
import srwz_texture as texture  # noqa: E402
from test_srwz_iso import fixture_iso  # noqa: E402
from test_srwz_pipeline import make_tim2  # noqa: E402

TEST_TMP = PROJECT / "local" / "test-tmp"


class BatchTests(unittest.TestCase):
    def setUp(self):
        TEST_TMP.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=TEST_TMP)
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def invoke(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            status = batch.main(list(args))
        self.assertEqual(status, 0)
        output = Path(args[args.index("--output-dir") + 1])
        return json.loads((output / "report.json").read_text(encoding="utf-8")), output

    def test_directory_batch_writes_originals_and_candidate_names(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        (inputs / "direct.bin").write_bytes(make_tim2(texture.PSMCT32, 4, 4, tbw=4))
        (inputs / "indexed.bin").write_bytes(make_tim2())
        output = self.root / "out"
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(output), "--factor", "1"
        )
        self.assertEqual(report["summary"]["files_read"], 2)
        self.assertGreaterEqual(report["summary"]["decoded_candidates"], 2)
        self.assertFalse(report["summary"]["runtime_validated"])
        self.assertFalse(report["summary"]["all_bitmaps_verified"])
        self.assertTrue(list((output / "originals").glob("*.png")))
        self.assertTrue(list((output / "replacements").glob("*.png")))
        self.assertTrue(all(record.get("scale", {}).get("algorithm") == "none"
                            for record in report["records"] if record["status"] == "decoded"))

    def test_iso_batch_reads_member_and_preserves_image(self):
        payload = make_tim2(texture.PSMCT32, 4, 4, tbw=4)
        image = fixture_iso(payload)
        iso = self.root / "synthetic.iso"
        iso.write_bytes(image)
        before = iso.read_bytes()
        output = self.root / "iso-out"
        report, output = self.invoke(
            "--iso", str(iso), "--output-dir", str(output), "--factor", "2"
        )
        self.assertEqual(iso.read_bytes(), before)
        self.assertEqual(report["input"]["mode"], "iso")
        self.assertEqual(report["errors"], [])
        self.assertEqual(report["summary"]["files_read"], 3)
        self.assertGreaterEqual(report["summary"]["decoded_candidates"], 1)
        self.assertTrue(list((output / "hd").glob("*.png")))
        self.assertTrue(list((output / "replacements").glob("*.png")))
        from PIL import Image
        hd = next((output / "hd").glob("*.png"))
        with Image.open(hd) as image_file:
            self.assertEqual(image_file.size, (8, 8))

    def test_dry_run_inventories_iso_without_writing_images(self):
        iso = self.root / "dry.iso"
        iso.write_bytes(fixture_iso(make_tim2(texture.PSMCT32, 4, 4, tbw=4)))
        output = self.root / "dry-out"
        report, output = self.invoke(
            "--iso", str(iso), "--output-dir", str(output), "--dry-run"
        )
        self.assertTrue(report["summary"]["dry_run"])
        self.assertEqual(report["summary"]["pictures_discovered"], 1)
        self.assertEqual(report["summary"]["pictures_processed"], 0)
        self.assertEqual(report["summary"]["coverage"]["not_processed_pictures"], 1)
        self.assertFalse(report["summary"]["coverage"]["processing_complete"])
        self.assertFalse((output / "originals").exists())
        self.assertFalse((output / "hd").exists())

    def test_banlz_record_is_discovered_without_raw_magic_scanning(self):
        plain = make_tim2(texture.PSMCT32, 4, 4, tbw=4)
        banlz = texture._banlz_module()
        compressed = banlz.compress_record(plain)
        views, errors = batch.discover_views(compressed, "stage.bin")
        self.assertEqual(errors, [])
        self.assertEqual(len(views), 2)  # raw (empty) + one decompressed view
        self.assertEqual(len(views[0].pictures), 0)
        self.assertEqual(len(views[1].pictures), 1)
        self.assertEqual(views[1].pictures[0]["psm"], texture.PSMCT32)

    def test_raw_prefixed_unknown_file_is_not_a_banlz_attempt(self):
        # Real raw containers can have an arbitrary prefix.  A plausible
        # varint in that prefix is not evidence of a compressed record.
        plain = make_tim2(texture.PSMCT32, 4, 4, tbw=4)
        views, errors = batch.discover_views(b"\xff" * 32 + plain, "unknown.bin")
        self.assertEqual(errors, [])
        self.assertEqual(len(views), 1)
        self.assertEqual(views[0].kind, "raw")
        self.assertEqual(len(views[0].pictures), 1)

    def test_plain_ascii_files_do_not_produce_banlz_errors(self):
        for payload in (b"ROOT!\0", b"SPLIT!!"):
            with self.subTest(payload=payload):
                views, errors = batch.discover_views(payload, "ROOT.BIN;1")
                self.assertEqual(errors, [])
                self.assertEqual(len(views), 1)
                self.assertEqual(views[0].pictures, [])

    def test_indexed_picture_without_clut_is_reported_not_guessed(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        (inputs / "no-palette.bin").write_bytes(make_tim2(clut=b""))
        output = self.root / "no-palette-out"
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(output), "--factor", "1"
        )
        self.assertEqual(report["summary"]["decoded_candidates"], 0)
        self.assertEqual(report["summary"]["unresolved_records"], 1)
        self.assertIn("CLUT", report["records"][0]["reason"])
        self.assertFalse(list((output / "originals").glob("*.png")))

    def test_identical_replacement_name_collision_is_visible(self):
        inputs = self.root / "duplicate-inputs"
        inputs.mkdir()
        payload = make_tim2(texture.PSMCT32, 4, 4, tbw=4)
        (inputs / "a.bin").write_bytes(payload)
        (inputs / "b.bin").write_bytes(payload)
        output = self.root / "duplicate-out"
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(output), "--factor", "1"
        )
        self.assertEqual(report["summary"]["replacement_collision_names"], 1)
        self.assertEqual(report["summary"]["replacement_conflict_names"], 0)
        self.assertEqual(report["summary"]["replacement_pending"], 0)
        self.assertEqual(len(list((output / "replacements").glob("*.png"))), 1)
        collisions = [r for r in report["records"] if r.get("replacement_collision")]
        self.assertEqual(len(collisions), 2)
        self.assertTrue(all(r["replacement_file"] for r in collisions))
        self.assertTrue(any("identical candidate" in warning for warning in report["warnings"]))

    def test_conflicting_replacement_name_is_preserved_not_overwritten(self):
        inputs = self.root / "conflict-inputs"
        inputs.mkdir()
        (inputs / "a.bin").write_bytes(make_tim2(
            texture.PSMCT32, 4, 4, tbw=4, image=b"\0" * 64
        ))
        (inputs / "b.bin").write_bytes(make_tim2(
            texture.PSMCT32, 4, 4, tbw=4, image=b"\1" * 64
        ))
        output = self.root / "conflict-out"
        with mock.patch.object(texture, "replacement_name", return_value="same.png"):
            report, output = self.invoke(
                "--input-dir", str(inputs), "--output-dir", str(output), "--factor", "1"
            )
        self.assertEqual(report["summary"]["replacement_collision_names"], 1)
        self.assertEqual(report["summary"]["replacement_conflict_names"], 1)
        self.assertEqual(report["summary"]["replacement_pending"], 2)
        self.assertEqual(report["summary"]["replacement_files"], 0)
        self.assertFalse(list((output / "replacements").glob("*.png")))
        preserved = [path for path in (output / "conflicts").rglob("*.png") if path.is_file()]
        self.assertEqual(len(preserved), 2)
        self.assertEqual(len({path.read_bytes() for path in preserved}), 2)
        self.assertTrue(all(r["replacement_pending"] for r in report["records"]))
        self.assertTrue(all(r["replacement_file"] is None for r in report["records"]))

    def test_direct_texa_preview_remains_replacement_pending(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        (inputs / "direct16.bin").write_bytes(make_tim2(texture.PSMCT16, 8, 8))
        output = self.root / "direct16-out"
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(output), "--factor", "1"
        )
        self.assertEqual(report["summary"]["decoded_candidates"], 1)
        self.assertEqual(report["summary"]["unresolved_records"], 0)
        self.assertEqual(report["summary"]["replacement_pending"], 1)
        self.assertEqual(report["summary"]["replacement_files"], 0)
        self.assertIn("TEXA", report["records"][0]["replacement_error"])

    def test_shade_boost_preview_does_not_modify_raw_replacement(self):
        inputs = self.root / "color-inputs"
        inputs.mkdir()
        (inputs / "direct.bin").write_bytes(make_tim2(texture.PSMCT32, 4, 4, tbw=4))
        output = self.root / "color-out"
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(output), "--factor", "1",
            "--shade-boost-preview", "--shade-boost-saturation", "100",
        )
        decoded = [record for record in report["records"] if record["status"] == "decoded"]
        self.assertEqual(len(decoded), 1)
        record = decoded[0]
        original = output / record["original"]
        replacement = output / record["replacement_file"]
        preview = output / record["color_preview"]["file"]
        self.assertEqual(original.read_bytes(), replacement.read_bytes())
        self.assertNotEqual(original.read_bytes(), preview.read_bytes())
        self.assertEqual(report["summary"]["color_previews"], 1)
        self.assertEqual(record["color_preview"]["saturation"], 100)


if __name__ == "__main__":
    unittest.main()
