"""Integrity checks for the byte-preserved first SRW Z translator return."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import unittest
from zipfile import ZipFile

PROJECT = Path(__file__).resolve().parents[1]
RETURN = PROJECT / "translations" / "pl1"
DRIVE_COPY = PROJECT.parent / "google_drive" / "Z_PL1.zip"
ARCHIVE_SHA256 = "615adfabcefcdb7d521a6a671b964d1dcac4663f5d1b3f819439fe88b1e9df0a"


class Pl1ReturnTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((RETURN / "MANIFEST.json").read_text(encoding="utf-8"))

    def test_manifest_covers_every_imported_markdown_byte_for_byte(self):
        files = self.manifest["files"]
        self.assertEqual(len(files), 17)
        self.assertEqual(sum(f["path"].startswith("PL/sceny/") for f in files), 6)
        self.assertEqual(sum(f["path"].startswith("PL/widoki/") for f in files), 11)
        self.assertEqual(
            {f["path"] for f in files},
            {p.relative_to(RETURN).as_posix() for p in (RETURN / "PL").rglob("*.md")},
        )
        for entry in files:
            with self.subTest(path=entry["path"]):
                data = (RETURN / entry["path"]).read_bytes()
                self.assertEqual(len(data), entry["size_bytes"])
                self.assertEqual(hashlib.sha256(data).hexdigest(), entry["sha256"])
                lines = data.decode("utf-8-sig").splitlines()
                slots = [line for line in lines if line.lstrip().startswith("PL:")]
                self.assertEqual(len(slots), entry["pl_slots"])
                self.assertEqual(
                    sum(bool(line.split("PL:", 1)[1].strip()) for line in slots),
                    entry["pl_filled"],
                )
                self.assertEqual(
                    sum(not bool(line.split("PL:", 1)[1].strip()) for line in slots),
                    entry["pl_empty"],
                )

    def test_totals_describe_partial_return_not_complete_translation(self):
        self.assertEqual(
            self.manifest["totals"],
            {"markdown_files": 17, "pl_slots": 42797, "pl_filled": 41968, "pl_empty": 829},
        )
        self.assertFalse(self.manifest["independent_runtime_validation"])
        self.assertIn("częściowa", (RETURN / "README.md").read_text(encoding="utf-8"))

    def test_local_drive_copy_is_unchanged_and_import_matches_members(self):
        if not DRIVE_COPY.is_file():
            self.skipTest("ignored Drive download is not present")
        self.assertEqual(hashlib.sha256(DRIVE_COPY.read_bytes()).hexdigest(), ARCHIVE_SHA256)
        with ZipFile(DRIVE_COPY) as archive:
            self.assertIsNone(archive.testzip())
            members = [info for info in archive.infolist() if not info.is_dir()]
            self.assertEqual(len(members), 17)
            for info in members:
                with self.subTest(member=info.filename):
                    self.assertEqual((RETURN / Path(info.filename)).read_bytes(), archive.read(info))


if __name__ == "__main__":
    unittest.main()
