"""Focused synthetic checks for explicit SRW Z metadata and coverage helpers."""
from __future__ import annotations

import contextlib
import io
import json
import os
import struct
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import numpy as np
from PIL import Image

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "tools"))
sys.path.insert(0, str(PROJECT / "tests"))
import srwz_batch as batch  # noqa: E402
import srwz_extras as extras  # noqa: E402
import srwz_texture as texture  # noqa: E402
from test_srwz_pipeline import make_tim2  # noqa: E402

TEST_TMP = PROJECT / "local" / "test-tmp"


def multi_picture_tim2(first: bytes, second: bytes) -> bytes:
    """Combine two synthetic picture payloads into one TIM2 record."""

    return b"TIM2" + struct.pack("<BBH", 4, 0, 2) + b"\0" * 8 + first[16:] + second[16:]


class ExtrasTests(unittest.TestCase):
    def setUp(self):
        TEST_TMP.mkdir(parents=True, exist_ok=True)
        self.temporary = tempfile.TemporaryDirectory(dir=TEST_TMP)
        self.root = Path(self.temporary.name)

    def tearDown(self):
        self.temporary.cleanup()

    def json_file(self, name: str, value) -> Path:
        path = self.root / name
        path.write_text(json.dumps(value), encoding="utf-8")
        return path

    def invoke(self, *args):
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            status = batch.main(list(args))
        self.assertEqual(status, 0)
        output = Path(args[args.index("--output-dir") + 1])
        return json.loads((output / "report.json").read_text(encoding="utf-8")), output

    def test_category_and_association_wildcards_are_explicit(self):
        category_path = self.json_file("categories.json", {"categories": [
            {"source": "a.bin", "view": "raw", "tim2_offset": "0x20",
             "picture": 1, "category": "portrait"},
            {"source": "a.bin", "tim2_offset": "0x20", "category": "mech"},
        ]})
        categories = extras.load_category_map(category_path)
        self.assertEqual(extras.category_for(categories, "a.bin", "raw", 0x20, 1), "portrait")
        self.assertEqual(extras.category_for(categories, "a.bin", "raw", 0x20, 0), "mech")
        self.assertEqual(extras.category_for(categories, "a.bin", "banlz[3]", 0x20, 1), "mech")
        self.assertEqual(extras.category_for(categories, "a.bin", "raw", 0x30, 0), "unclassified")

        association_path = self.json_file("associations.json", {"associations": [{
            "image": {"source": "a.bin", "tim2_offset": "0x20"},
            "palette": {"source": "b.bin", "tim2_offset": "0x40", "picture": 0},
            "unit": 0, "entries": 16, "permutation": "none",
        }]})
        associations = extras.load_palette_associations(association_path)
        self.assertIsNotNone(extras.associations_for(associations, "a.bin", "raw", 0x20, 0))
        self.assertIsNotNone(extras.associations_for(associations, "a.bin", "banlz[3]", 0x20, 1))
        self.assertIsNone(extras.associations_for(associations, "a.bin", "raw", 0x30, 0))

        compact = self.json_file("compact.json", {"categories": {"a.bin": {"0x20": "mech"}}})
        compact_map = extras.load_category_map(compact)
        self.assertEqual(extras.category_for(compact_map, "a.bin", "raw", 0x20, 4), "mech")

        invalid = self.json_file("invalid.json", {"associations": [{
            "image": {"source": "a.bin", "tim2_offset": 0},
            "palette": {"source": "b.bin", "view": "*", "tim2_offset": 0},
        }]})
        with self.assertRaises(ValueError):
            extras.load_palette_associations(invalid)

    def test_external_palette_decodes_image_without_own_clut(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        image_bytes = make_tim2(clut=b"")
        palette_bytes = make_tim2()
        (inputs / "image.bin").write_bytes(image_bytes)
        (inputs / "palette.bin").write_bytes(palette_bytes)
        categories = self.json_file("categories.json", {"categories": [
            {"source": "image.bin", "tim2_offset": 0, "category": "mech"},
        ]})
        associations = self.json_file("associations.json", {"associations": [{
            "image": {"source": "image.bin", "tim2_offset": 0},
            "palette": {"source": "palette.bin", "tim2_offset": 0, "picture": 0},
            "unit": 0, "entries": 16, "permutation": "none",
        }]})
        output = self.root / "out"
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(output), "--factor", "1",
            "--no-hash", "--category-map", str(categories),
            "--palette-associations", str(associations),
        )
        record = next(item for item in report["records"]
                      if item["source"] == "image.bin" and item["status"] == "decoded")
        self.assertEqual(record["category"], "mech")
        self.assertTrue(record["palette"]["explicit_association"])
        self.assertEqual(record["palette"]["reference"]["source"], "palette.bin")
        image_picture = texture.parse_tim2(image_bytes)[0]
        palette_picture = texture.parse_tim2(palette_bytes)[0]
        expected = texture.decode_indexed(
            image_picture, image_bytes, palette_picture, palette_bytes,
            unit=0, entries=16, permutation="none",
        )
        with Image.open(output / record["original"]) as image:
            actual = np.asarray(image.convert("RGBA"))
        np.testing.assert_array_equal(actual, expected)
        self.assertEqual(report["summary"]["decoded_pictures"], 2)
        self.assertEqual(report["summary"]["coverage"]["discovered_pictures"], 2)
        self.assertTrue(report["summary"]["coverage"]["processing_complete"])
        self.assertFalse(report["summary"]["coverage"]["complete"])
        self.assertFalse(report["summary"]["runtime_validated"])
        self.assertEqual(report["summary"]["contact_sheet"], "contact_sheet.png")
        self.assertTrue((output / "contact_sheet.png").is_file())

    def test_multi_picture_palette_reference_is_not_shared_automatically(self):
        first = make_tim2(clut=b"")
        second = make_tim2()
        combined = multi_picture_tim2(first, second)
        inputs = self.root / "inputs"
        inputs.mkdir()
        (inputs / "multi.bin").write_bytes(combined)
        associations = self.json_file("associations.json", {"associations": [{
            "image": {"source": "multi.bin", "view": "raw", "tim2_offset": 0, "picture": 0},
            "palette": {"source": "multi.bin", "view": "raw", "tim2_offset": 0, "picture": 1},
            "unit": 0, "entries": 16, "permutation": "none",
        }]})

        without, _ = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(self.root / "without"),
            "--factor", "1", "--no-hash",
        )
        first_without = next(item for item in without["records"] if item["picture"] == 0)
        self.assertEqual(first_without["status"], "unresolved")

        with_association, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(self.root / "with"),
            "--factor", "1", "--no-hash", "--palette-associations", str(associations),
        )
        first = next(item for item in with_association["records"]
                     if item["picture"] == 0 and item["status"] == "decoded")
        self.assertEqual(first["palette"]["reference"]["picture"], 1)
        pictures = texture.parse_tim2(combined)
        expected = texture.decode_indexed(
            pictures[0], combined, pictures[1], combined,
            unit=0, entries=16, permutation="none",
        )
        with Image.open(output / first["original"]) as image:
            np.testing.assert_array_equal(np.asarray(image.convert("RGBA")), expected)
        self.assertEqual(with_association["summary"]["coverage"]["discovered_pictures"], 2)
        self.assertEqual(with_association["summary"]["coverage"]["decoded_pictures"], 2)

    def test_missing_external_palette_is_unresolved_not_a_fallback(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        (inputs / "image.bin").write_bytes(make_tim2(clut=b""))
        associations = self.json_file("associations.json", {"associations": [{
            "image": {"source": "image.bin", "tim2_offset": 0},
            "palette": {"source": "missing.bin", "tim2_offset": 0},
        }]})
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(self.root / "out"),
            "--factor", "1", "--no-hash", "--palette-associations", str(associations),
        )
        record = next(item for item in report["records"] if item["source"] == "image.bin")
        self.assertEqual(record["status"], "unresolved")
        self.assertIn("palette source", record["reason"])
        self.assertFalse((output / "originals").exists())
        self.assertEqual(report["summary"]["coverage"]["unresolved_pictures"], 1)
        self.assertTrue(report["summary"]["coverage"]["processing_complete"])
        self.assertFalse(report["summary"]["coverage"]["complete"])
        self.assertEqual(report["summary"]["rejected_variants"], 1)

    def test_coverage_groups_palette_variants_by_structural_picture(self):
        base = {
            "source": "a.bin", "view": "raw", "container_offset": 0,
            "tim2_offset": 0, "picture": 0, "psm": texture.PSMT4,
            "dimensions": [32, 16], "mip": 1,
        }
        records = [
            {**base, "candidate_id": "a", "status": "decoded", "category": "mech",
             "rejections": [{"reason": "bad variant"}]},
            {**base, "candidate_id": "b", "status": "decoded", "category": "mech"},
            {**base, "tim2_offset": 0x100, "candidate_id": "c", "status": "unresolved",
             "category": "unclassified", "reason": "no CLUT"},
        ]
        files = [{"source": "a.bin", "raw_pictures": 2, "banlz_views": 0, "banlz_pictures": 0}]
        report = extras.coverage_report(files, records, [], discovered=2, processed=2)
        self.assertEqual(report["discovered_pictures"], 2)
        self.assertEqual(report["decoded_pictures"], 1)
        self.assertEqual(report["unresolved_pictures"], 1)
        self.assertEqual(report["decoded_candidates"], 2)
        self.assertEqual(report["rejected_candidates"], 1)
        self.assertTrue(report["processing_complete"])
        self.assertTrue(report["scan_complete"])
        self.assertFalse(report["complete"])
        self.assertEqual(report["categories"]["mech"], {"decoded": 1})

    def test_contact_sheet_filters_categories_and_uses_relative_manifest_path(self):
        originals = self.root / "originals"
        originals.mkdir()
        for name, colour in (("a.png", (255, 0, 0, 255)), ("b.png", (0, 255, 0, 255))):
            Image.new("RGBA", (2, 2), colour).save(originals / name)
        records = [
            {"status": "decoded", "original": "originals/a.png", "candidate_id": "a",
             "category": "mech"},
            {"status": "decoded", "original": "originals/b.png", "candidate_id": "b",
             "category": "portrait"},
        ]
        sheet = extras.make_contact_sheet(records, self.root, self.root / "sheet.png", category="mech")
        self.assertEqual(sheet["file"], "sheet.png")
        self.assertEqual(len(sheet["records"]), 1)
        self.assertEqual(sheet["records"][0]["candidate_id"], "a")
        self.assertTrue((self.root / sheet["file"]).is_file())
        with self.assertRaises(ValueError):
            extras.make_contact_sheet(records, self.root, self.root / "none.png", category="absent")

    def test_windows_environment_settings_are_fallbacks(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        (inputs / "direct.bin").write_bytes(make_tim2(texture.PSMCT32, 4, 4, tbw=4))
        categories = self.json_file("categories.json", {"categories": [
            {"source": "direct.bin", "tim2_offset": 0, "category": "mech"},
        ]})
        environment = {
            "SRWZ_HD_CATEGORY_MAP": str(categories),
            "SRWZ_HD_TARGET_WIDTH": "16",
            "SRWZ_HD_TARGET_HEIGHT": "16",
        }
        with mock.patch.dict(os.environ, environment, clear=False):
            report, output = self.invoke(
                "--input-dir", str(inputs), "--output-dir", str(self.root / "env-out"),
                "--factor", "2", "--no-hash",
            )
            record = next(item for item in report["records"] if item["status"] == "decoded")
            self.assertEqual(record["category"], "mech")
            with Image.open(output / record["hd"]) as image:
                self.assertEqual(image.size, (16, 16))
            # Explicit CLI canvas dimensions win over the environment fallback.
            cli_report, cli_output = self.invoke(
                "--input-dir", str(inputs), "--output-dir", str(self.root / "cli-out"),
                "--factor", "2", "--no-hash", "--target-width", "8", "--target-height", "8",
            )
            cli_record = next(item for item in cli_report["records"] if item["status"] == "decoded")
            with Image.open(cli_output / cli_record["hd"]) as image:
                self.assertEqual(image.size, (8, 8))

    def test_target_canvas_is_padded_but_never_a_replacement(self):
        inputs = self.root / "inputs"
        inputs.mkdir()
        (inputs / "direct.bin").write_bytes(make_tim2(texture.PSMCT32, 4, 4, tbw=4))
        report, output = self.invoke(
            "--input-dir", str(inputs), "--output-dir", str(self.root / "out"),
            "--factor", "2", "--no-hash", "--target-width", "16", "--target-height", "16",
        )
        record = next(item for item in report["records"] if item["status"] == "decoded")
        with Image.open(output / record["hd"]) as image:
            self.assertEqual(image.size, (16, 16))
            self.assertEqual(image.getpixel((15, 15))[3], 0)
        self.assertIn("transparent", record["scale"]["canvas"])
        self.assertEqual(report["summary"]["replacement_files"], 0)
        self.assertTrue(record["replacement_pending"])

        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            status = batch.main([
                "--input-dir", str(inputs), "--output-dir", str(self.root / "invalid"),
                "--factor", "1", "--target-4k",
            ])
        self.assertEqual(status, 2)


if __name__ == "__main__":
    unittest.main()
